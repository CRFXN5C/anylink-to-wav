# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
"""Convert a single music share link or a local audio file to verified WAV."""
from __future__ import annotations

import argparse
import http.client
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit, urljoin

import kugou
import soda

AUDIO = {".mp3", ".flac", ".wav", ".m4a", ".ogg", ".ncm"}
HOSTS = {"music.163.com", "y.music.163.com"}
TOOLS = {"ffmpeg": "FFMPEG", "ffprobe": "FFPROBE", "yt-dlp": "YTDLP",
         "ncmctl": "NCMCTL", "ncmdump": "NCMDUMP"}


class Error(Exception):
    def __init__(self, message="需要一条支持平台的单曲链接或一个本地音频文件", code=2):
        super().__init__(message)
        self.code = code


QQ_HOSTS = {"y.qq.com", "i.y.qq.com", "c6.y.qq.com", "c.y.qq.com"}
QQ_BASE = "https://y.qq.com/n/ryqq/songDetail/"


def qq_link(link):
    for _ in range(4):
        u = urlsplit(link)
        if (u.scheme != "https" or u.netloc.lower() not in QQ_HOSTS
                or not link.isascii() or len(link) > 8192 or re.search(r"[\x00-\x20\\]", link)):
            break
        match = re.fullmatch(r"/(?:n/ryqq(?:_v2)?/songDetail|n/yqq/song|n/song)/([A-Za-z0-9]{14})(?:\.html)?/?", u.path)
        if match:
            return QQ_BASE + match[1]
        query = parse_qs(u.query, keep_blank_values=True)
        if u.path in ("/n2/m/share/details/song.html", "/n2/m/share/song.html",
                      "/v8/playsong.html", "/n/yqq/song.html"):
            mids = query.get("songmid", []) + query.get("mid", [])
            if len(mids) == 1 and re.fullmatch("[A-Za-z0-9]{14}", mids[0]):
                return QQ_BASE + mids[0]
        codes = query.get("__", [])
        if u.path != "/base/fcgi-bin/u" or len(codes) != 1 or not re.fullmatch(r"[-\w]{1,100}", codes[0], re.ASCII):
            break
        conn = http.client.HTTPSConnection(u.netloc.lower(), timeout=12)
        try:
            conn.request("GET", "/base/fcgi-bin/u?__=" + codes[0])
            reply = conn.getresponse()
            if reply.status not in (301, 302, 303, 307, 308):
                break
            link = reply.getheader("Location", "")
        except (OSError, http.client.HTTPException):
            raise Error("QQ 音乐短链解析失败，请使用单曲详情页", 4) from None
        finally:
            conn.close()
    raise Error("请使用带歌曲 MID 的 QQ 音乐单曲链接")


def adapter(url):
    host = urlsplit(url).netloc.lower()
    if host in kugou.HOSTS:
        return kugou
    if host in soda.HOSTS:
        return soda
    return None


def fetch_public(provider, url, folder):
    """Follow only provider CDN redirects. Never pass signed URLs to a process."""
    try:
        media, duration = provider.resolve(url)
        for _ in range(5):
            u = urlsplit(media)
            host = u.netloc.lower()
            allowed = any(host == h or host.endswith("." + h) for h in provider.MEDIA_HOSTS)
            if (u.scheme != "https" or not allowed or not re.fullmatch(r"[a-z0-9.-]+", host)
                    or not media.isascii() or len(media) > 16384 or re.search(r"[\x00-\x20\\]", media)):
                raise Error("音频地址超出平台范围", 4)
            conn = http.client.HTTPSConnection(host, timeout=30)
            try:
                conn.request("GET", u.path + ("?" + u.query if u.query else ""), headers=provider.HEADERS)
                reply = conn.getresponse()
                if reply.status in (301, 302, 303, 307, 308):
                    media = urljoin(media, reply.getheader("Location", ""))
                    continue
                if reply.status != 200:
                    raise Error("平台未返回完整音频", 4)
                source = folder / ("source.mp3" if provider is kugou else "source.m4a")
                total = 0
                try:
                    with source.open("xb") as out:
                        while True:
                            try:
                                chunk = reply.read(128 * 1024)
                            except OSError:
                                raise Error("音频传输中断", 4) from None
                            if not chunk:
                                break
                            total += len(chunk)
                            if total > 512 * 1024 * 1024:
                                raise Error("单曲音源超过 512 MiB", 4)
                            out.write(chunk)
                except OSError:
                    raise Error("无法写入临时音频，请检查目录权限及剩余空间", 6) from None
                if not total or total != int(reply.getheader("Content-Length", str(total))):
                    raise Error("平台音频传输不完整", 4)
                actual = probe(source, folder)[3]
                if not math.isfinite(actual) or actual <= 0 or abs(actual - duration) > 2:
                    raise Error("音源与标称时长不符，未保存", 4)
                return source
            finally:
                conn.close()
    except (OSError, ValueError, OverflowError, http.client.HTTPException):
        raise Error("未取得完整公开音源，请检查网络、曲目权限或试听限制", 4) from None
    raise Error("音频地址跳转过多", 4)


def parse_link(text: str) -> str:
    """Discard share tracking parameters. Never forward arbitrary URLs."""
    links = re.findall(r"""https?://[^\s<>"'，。！？、）】]+""", text, re.I)
    if len(links) != 1 or len(text) > 8192 or len(re.findall("https?://", text, re.I)) != 1:
        raise Error()
    link = links[0].rstrip(").,;!]")
    for hop in range(4):
        try:
            u = urlsplit(link)
        except ValueError:
            raise Error() from None
        if len(link) > 8192 or u.scheme != "https" or "\\" in link or not link.isascii():
            raise Error()
        if hop == 0:
            provider = adapter(link)
            if provider or u.netloc.lower() in QQ_HOSTS:
                try:
                    return provider.canonical(link) if provider else qq_link(link)
                except OSError:
                    raise Error("单曲分享页请求失败，请检查网络或链接", 4) from None
                except (ValueError, OverflowError):
                    raise Error("无法解析单曲分享链接，请检查格式或使用完整详情页") from None
        if u.netloc.lower() == "163cn.tv":
            if not re.fullmatch(r"/[a-zA-Z0-9_-]{1,128}/?", u.path):
                raise Error()
            # Only request this fixed host, never follow a redirect automatically.
            conn = http.client.HTTPSConnection("163cn.tv", timeout=10)
            try:
                conn.request("GET", u.path)
                response = conn.getresponse()
                if response.status not in (301, 302, 303, 307, 308):
                    raise Error("短链没有返回跳转，请复制完整单曲链接", 4)
                link = response.getheader("Location", "")
            except (OSError, http.client.HTTPException):
                raise Error("短链解析失败，请使用完整单曲链接", 4) from None
            finally:
                conn.close()
            continue
        if u.netloc.lower() not in HOSTS:
            raise Error()
        path, query = u.path, u.query
        if path in ("", "/") and u.fragment.startswith("/"):
            path, _, query = u.fragment.partition("?")
        ids = parse_qs(query, keep_blank_values=True).get("id", [])
        if path not in ("/song", "/m/song") or len(ids) != 1:
            raise Error()
        if not re.fullmatch(r"[1-9][0-9]{0,18}", ids[0]):
            raise Error()
        return "https://music.163.com/song?id=" + ids[0]
    raise Error("短链跳转过多，请使用完整单曲链接", 4)


def tool(name):
    override = os.getenv("NCMWAV_" + TOOLS[name])
    local = Path(__file__).resolve().parent / ".nw-tools"
    bundled = local / ("yt-dlp.whl" if name == "yt-dlp" else name + ".exe")
    if not override and os.name == "nt" and bundled.is_file():
        return str(bundled)
    path = override or shutil.which(name)
    if not path or not Path(path).is_absolute() or not Path(path).is_file():
        raise Error("请安装或检查工具路径 " + name, 3)
    if os.name == "nt" and Path(path).suffix.lower() != ".exe":
        raise Error("Windows 工具必须是 EXE 文件", 3)
    return path


def run(name, args, folder, code=5):
    """Keep raw third-party output private, including signed URLs and paths."""
    exe = tool(name)
    env = {k: v for k, v in os.environ.items()
           if k.upper() in {"PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR",
                            "LOCALAPPDATA", "APPDATA", "TEMP", "TMP", "TMPDIR",
                            "LANG", "LC_ALL", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY",
                            "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "SSL_CERT_FILE"}}
    command = [exe]
    if name == "yt-dlp" and exe.endswith(".whl"):
        # The pure Python wheel is importable as a zip; isolate it from site packages.
        command = [sys.executable, "-IS", "-c",
                   "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));"
                   "runpy.run_module('yt_dlp',run_name='__main__')", exe]
    options = dict(stdin=subprocess.DEVNULL, capture_output=True)
    if os.name == "nt" and name == "ncmctl":
        # ncmctl 0.8.1 initializes a console progress bar even for a single song.
        # Piping its handles causes ERROR_INVALID_HANDLE on Windows.
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = subprocess.SW_HIDE
        options = dict(creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=info)
    try:
        proc = subprocess.run([*command, *args], cwd=folder, env=env, timeout=1800, **options)
    except subprocess.TimeoutExpired:
        raise Error(name + " 超时", code) from None
    except OSError:
        raise Error("无法启动 " + name, 3) from None
    if proc.returncode:
        if name == "yt-dlp" and args[-1].startswith(QQ_BASE):
            raise Error("QQ 音乐未返回音源，可能需要登录或无权限，请检查网络或改用本地文件", 4)
        raise Error(name + " 执行失败，请检查工具、输入或访问权限", code)
    return proc.stdout


def single_audio(folder, code):
    files = [p for p in folder.rglob("*") if p.suffix.lower() in AUDIO | {".webm", ".aac", ".opus"}
             and p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(folder)
             and p.stat().st_size]
    if len(files) != 1:
        raise Error("没有得到唯一的有效音频文件", code)
    return files[0]


def download(url: str, folder: Path, args) -> Path:
    provider = adapter(url)
    if provider:
        return fetch_public(provider, url, folder)
    if args.backend == "ncmctl":
        command = ["download", "--parallel", "1", "--level", args.level or "lossless",
                   "--output", str(folder)]
        if args.strict:
            command.append("--strict")
        run("ncmctl", [*command, url], folder, 4)
    else:
        auth = []
        if getattr(args, "qq_session", False):
            if not url.startswith(QQ_BASE):
                raise Error("--qq-session 仅支持 QQ 音乐")
            # Fixed private location. yt-dlp owns this file and may update it.
            session = Path.home() / ".ncmwav" / "qq.cookies.txt"
            if not session.is_file() or session.is_symlink():
                raise Error("缺少本人配置的 QQ 音乐专用会话文件", 4)
            auth = ["--cookies", str(session)]
        raw = run("yt-dlp", [*auth, "--no-simulate", "--print", "before_dl:%(duration)s",
                       "--ignore-config", "--no-plugin-dirs", "--no-cache-dir",
                       "--no-playlist", "--abort-on-unavailable-fragments",
                       "--retries", "1", "--quiet", "-f", "bestaudio/best",
                       "-o", "source.%(ext)s", "--", url], folder, 4)
    source = single_audio(folder, 4)
    if args.backend == "yt-dlp" and re.fullmatch(rb"[0-9]+(?:\.[0-9]+)?", raw.strip()):
        actual = probe(source, folder)[3]
        if actual and actual + 2 < float(raw.strip()):
            raise Error("音源短于标称时长，可能是试听片段，未保存", 4)
    return source


def probe(path, work):
    raw = run("ffprobe", ["-v", "error", "-protocol_whitelist", "file", "-select_streams",
                          "a:0", "-show_entries", "stream=codec_name,sample_rate,channels,duration",
                          "-of", "json", str(path)], work)
    try:
        stream = json.loads(raw)["streams"][0]
        return (int(stream["sample_rate"]), int(stream["channels"]),
                stream["codec_name"], float(stream.get("duration", 0)))
    except (ValueError, IndexError, KeyError, TypeError):
        raise Error("无法确定音频参数", 5) from None


def ffmpeg(path, work, output):
    return run("ffmpeg", ["-nostdin", "-n", "-v", "error", "-xerror",
                          "-protocol_whitelist", "file", "-i", str(path),
                          "-map", "0:a:0", "-vn", "-map_metadata", "-1",
                          "-c:a", "pcm_s24le", *output], work)


def convert(source: Path, work: Path):
    if source.suffix.lower() == ".ncm":
        unpacked = work / "unpacked"
        unpacked.mkdir()
        run("ncmdump", [str(source), "-o", str(unpacked)], work)
        source = single_audio(unpacked, 5)
    wav = work / "audio.wav"
    before = probe(source, work)
    ffmpeg(source, work, ["-rf64", "auto", str(wav)])
    rate, channels, codec, seconds = probe(wav, work)
    if (rate, channels) != before[:2] or codec != "pcm_s24le" or not math.isfinite(seconds) or seconds <= 0:
        raise Error("WAV 参数校验失败", 5)
    hashes = [ffmpeg(p, work, ["-f", "hash", "-hash", "sha256", "-"]).strip()
              for p in (source, wav)]
    if not re.fullmatch(rb"SHA256=[a-f0-9]{64}", hashes[0]) or hashes[0] != hashes[1]:
        raise Error("完整解码后 PCM 校验失败", 5)
    return wav, dict(sample_rate=rate, channels=channels, seconds=round(seconds, 6))


def process(args):
    if args.backend != "ncmctl" and (args.level or args.strict):
        raise Error("音质参数仅适用于 ncmctl")
    if args.check:
        if args.qq_session:
            raise Error("--check 仅检查工具，不接受账号选项")
        if args.input is not None:
            raise Error("--check 不接受输入文件或链接")
        available = {}
        for name in TOOLS:
            try:
                tool(name)
                available[name] = True
            except Error:
                available[name] = False
        ok = all(available[n] for n in ("ffmpeg", "ffprobe", args.backend))
        return dict(ok=ok, code=0 if ok else 3, tools=available)
    text = args.input
    if text is None:
        if sys.stdin.isatty() and not args.json:
            print("粘贴支持平台的单曲链接或本地音频路径，按回车确认", file=sys.stderr)
        if hasattr(sys.stdin, "buffer") and not sys.stdin.isatty():
            try:
                text = sys.stdin.buffer.readline(8193).decode("utf-8-sig").strip()
            except UnicodeDecodeError:
                raise Error("标准输入需要 UTF-8") from None
        else:
            text = sys.stdin.readline(8193).strip()
    if not text or len(text) > 8192 or "\0" in text:
        raise Error()
    if re.search("https?://", text, re.I):
        url = parse_link(text)
        provider = adapter(url)
        if args.qq_session and (not url.startswith(QQ_BASE) or args.backend != "yt-dlp"):
            raise Error("--qq-session 仅支持 QQ 音乐和默认下载后端")
        if args.backend == "ncmctl" and (provider or url.startswith(QQ_BASE)):
            raise Error("ncmctl 只适用于网易云，请使用默认模式")
        if provider:
            stem = provider.stem(url)
        elif url.startswith(QQ_BASE):
            stem = "qq-" + url[len(QQ_BASE):]
        else:
            stem = "song-" + url.split("=")[-1]
    else:
        url = None
        if args.qq_session:
            raise Error("--qq-session 仅支持 QQ 音乐链接")
        if args.link_only:
            raise Error("仅接受支持平台的单曲链接")
        source = Path(text.strip('"')).expanduser().resolve()
        if source.suffix.lower() not in AUDIO or not source.is_file():
            raise Error()
        if args.level or args.strict:
            raise Error("本地文件无需下载音质参数")
        stem = source.stem
    directory = Path(args.output).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    dest = directory / (stem + ".wav")
    if os.path.lexists(dest):
        raise Error("目标已存在，请改用其他输出目录", 6)
    with tempfile.TemporaryDirectory(dir=directory, prefix=".ncmwav-") as tmp:
        work = Path(tmp).resolve()
        if url:
            folder = work / "download"
            folder.mkdir()
            source = download(url, folder, args)
        wav, meta = convert(source, work)
        # Exclusive creation also protects against concurrent runs.
        with wav.open("rb") as src, dest.open("xb") as out:
            try:
                shutil.copyfileobj(src, out)
                out.flush()
                os.fsync(out.fileno())
            except BaseException:
                out.close()
                dest.unlink()
                raise
    return dict(ok=True, code=0, file=dest.name, **meta)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Error("参数错误，请运行 --help")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("input", nargs="?", help="单曲链接、分享文字或本地音频；省略则读一行")
    parser.add_argument("-o", "--output", default="output", help="输出目录，默认 ./output")
    parser.add_argument("--backend", choices=("yt-dlp", "ncmctl"), default="yt-dlp")
    parser.add_argument("--level", choices=("standard", "higher", "exhigh", "lossless", "hires"))
    parser.add_argument("--strict", action="store_true", help="指定音质不可用时跳过")
    parser.add_argument("--check", action="store_true", help="检查依赖路径")
    parser.add_argument("--qq-session", action="store_true", help="授权 yt-dlp 使用并更新本人预先配置的 QQ 音乐专用会话")
    parser.add_argument("--link-only", action="store_true", help="只接受分享链接，禁止本地文件输入")
    parser.add_argument("--json", action="store_true", help="输出一条 JSON")
    try:
        result = process(parser.parse_args(argv))
    except Error as exc:
        result = dict(ok=False, code=exc.code, error=str(exc))
    except (OSError, RuntimeError, ValueError):
        result = dict(ok=False, code=6, error="文件或目录操作失败，请检查路径、权限与空间")
    except KeyboardInterrupt:
        result = dict(ok=False, code=130, error="已中断")
    if "--json" in argv:
        print(json.dumps(result, ensure_ascii=True, allow_nan=False))
    elif "tools" in result:
        for name, found in result["tools"].items():
            print(name, "已找到" if found else "未找到")
    elif result["ok"]:
        print(f"已保存 {result['file']}  ·  {result['sample_rate']} Hz  ·  "
              f"{result['channels']} 声道  ·  {result['seconds']} 秒")
    else:
        print(result["error"], file=sys.stderr)
    return result["code"]


if __name__ == "__main__":
    raise SystemExit(main())
