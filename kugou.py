# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
"""KuGou public song pages and anonymous play metadata; no login or fallback."""
import http.client
import json
import re
from urllib.parse import parse_qs, urlsplit

HOSTS = {"www.kugou.com", "m.kugou.com", "t1.kugou.com"}
MEDIA_HOSTS = ("sharefs.kugou.com",)
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MusicToWav/1.0)"}
_BASE = "https://www.kugou.com/song/#hash="
_HASH = re.compile(r"[a-fA-F0-9]{32}")
_ID = r"[a-zA-Z0-9_-]{1,64}"


def _request(host, path):
    """Use only fixed official hosts. Redirect targets are parsed before any use."""
    client = http.client.HTTPSConnection(host, timeout=15)
    try:
        client.request("GET", path, headers=HEADERS)
        reply = client.getresponse()
        if reply.status in (301, 302, 303, 307, 308):
            return reply.getheader("Location", ""), ""
        if reply.status == 200:
            data = reply.read(1_000_001)
            if len(data) <= 1_000_000:
                return "", data.decode("utf-8")
    except (http.client.HTTPException, OSError, UnicodeError):
        raise ConnectionError("酷狗公开页面暂不可用，请稍后重试") from None
    finally:
        client.close()
    raise ConnectionError("酷狗没有返回可用的单曲数据")


def _from_page(page):
    # Parse the page's track array only. Other hashes may refer to recommendations.
    match = re.search(r"\bdataFromSmarty\s*=\s*(?=\[)", page)
    if match:
        try:
            rows, _ = json.JSONDecoder().raw_decode(page, match.end())
            if len(rows) == 1 and isinstance(rows[0], dict):
                value = rows[0].get("hash")
                if isinstance(value, str) and _HASH.fullmatch(value):
                    return _BASE + value.upper()
        except (ValueError, RecursionError):
            raise ValueError("酷狗单曲数据格式异常") from None
    raise ValueError("酷狗页面没有唯一的单曲信息，请使用单曲详情链接")


def canonical(url: str) -> str:
    """Reduce song, mixsong and share URLs to an untracked song hash."""
    for _ in range(4):
        if not url or len(url) > 8192 or "\\" in url or any(c.isspace() for c in url):
            break
        try:
            u = urlsplit(url)
        except ValueError:
            break
        host = u.netloc.lower()
        if u.scheme != "https" or host not in HOSTS:
            break
        params = parse_qs(u.query, keep_blank_values=True)
        if host == "www.kugou.com" and u.path in ("/song", "/song/"):
            values = params.get("hash", []) + parse_qs(u.fragment, keep_blank_values=True).get("hash", [])
            if len(values) == 1 and _HASH.fullmatch(values[0]):
                return _BASE + values[0].upper()
            break
        if host == "t1.kugou.com" and re.fullmatch(rf"/{_ID}/?", u.path):
            url, _ = _request(host, u.path)
            continue
        match = re.fullmatch(rf"/(mixsong|share)/({_ID})\.html", u.path)
        if host == "www.kugou.com" and match:
            kind, identifier = match.groups()
        elif host == "m.kugou.com" and u.path == "/share/song.html":
            chain = params.get("chain", [])
            if len(chain) != 1 or not re.fullmatch(_ID, chain[0]):
                break
            kind, identifier = "share", chain[0]
        else:
            break
        path = f"/{kind}/{identifier}.html"
        if kind == "share":
            path += "?id=" + identifier
        url, page = _request("www.kugou.com", path)
        if not url:
            return _from_page(page)
    raise ValueError("不支持此酷狗链接，请使用 HTTPS 单曲页或分享链接")


def _identity(url):
    value = url.removeprefix(_BASE)
    if not url.startswith(_BASE) or not _HASH.fullmatch(value):
        raise ValueError("需要规范的酷狗单曲链接")
    return value.upper()


def stem(url: str) -> str:
    return "kugou-" + _identity(url).lower()


def resolve(url: str) -> tuple[str, float]:
    identity = _identity(url)
    _, raw = _request("m.kugou.com", "/app/i/getSongInfo.php?cmd=playInfo&hash=" + identity)
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise TypeError
        if data.get("status") != 1 or not data.get("url") or data.get("isFreePart"):
            raise ValueError
        if str(data.get("hash", "")).upper() != identity:
            raise ValueError
        media = data["url"]
        seconds = float(data["timeLength"])
        if not isinstance(media, str) or len(media) > 8192 or "\\" in media:
            raise ValueError
        parts = urlsplit(media)
        if (parts.scheme == "https" and parts.netloc.lower() in MEDIA_HOSTS
                and "/full/" in parts.path and 0 < seconds <= 86400):
            return media, seconds
    except (KeyError, TypeError, ValueError, OverflowError, RecursionError):
        raise ValueError("酷狗未提供可验证的公开完整音源，可能受权限限制") from None
    raise ValueError("酷狗音源为试听片段或来源无法确认")
