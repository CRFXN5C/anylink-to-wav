# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
# Portions adapted from ucmao/media-parser (MIT). See licenses/media-parser.txt.
"""Public Qishui single-track share pages.

Adapted from ucmao/media-parser's QSMusicParser (MIT, see licenses/media-parser.txt).
https://github.com/ucmao/media-parser/blob/b333adceb2ab1c5b7e9867a59772f807efc6fbbd/src/parsers/qsmusic_parser.py
"""
from __future__ import annotations

import http.client
import json
import math
import re
from urllib.parse import parse_qs, urlsplit


HOSTS = {"qishui.douyin.com", "music.douyin.com"}
MEDIA_HOSTS = ("douyinvod.com", "qrstuvwxyzab.com")
HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://music.douyin.com/"}
_TRACK = "https://music.douyin.com/qishui/share/track?track_id="
_PAGE_LIMIT = 4 * 1024 * 1024


def _split(url):
    if (not isinstance(url, str) or not url.isascii() or len(url) > 8192
            or re.search(r"[\x00-\x20\x7f\\]", url)):
        raise ValueError("汽水链接无效")
    try:
        parts = urlsplit(url)
    except ValueError:
        raise ValueError("汽水链接无效") from None
    if parts.scheme != "https" or parts.netloc.lower() not in HOSTS:
        raise ValueError("仅接受汽水音乐官方 HTTPS 单曲链接")
    return parts


def _request(host, path, *, short):
    # Both the authority and path are reconstructed by canonical()/resolve().
    conn = http.client.HTTPSConnection(host, timeout=15)
    try:
        conn.request("GET", path, headers=HEADERS)
        response = conn.getresponse()
        if short and response.status in {301, 302, 303, 307, 308}:
            return response.getheader("Location", "")
        if not short and response.status == 200:
            raw = response.read(_PAGE_LIMIT + 1)
            if len(raw) <= _PAGE_LIMIT:
                return raw.decode("utf-8")
    except (http.client.HTTPException, OSError, UnicodeError):
        raise ConnectionError("汽水音乐请求失败，请检查网络") from None
    finally:
        conn.close()
    raise ConnectionError("汽水音乐链接不可用，请提供完整单曲链接")


def canonical(url: str) -> str:
    """Resolve a share code and discard campaign and sender parameters."""
    for _ in range(4):
        parts = _split(url)
        host = parts.netloc.lower()
        if host == "qishui.douyin.com" and re.fullmatch(r"/s/[A-Za-z0-9_-]{1,96}/?", parts.path):
            url = _request(host, parts.path, short=True)
            continue
        if parts.path.rstrip("/") == "/qishui/share/track":
            ids = parse_qs(parts.query, keep_blank_values=True).get("track_id", [])
            if len(ids) == 1 and re.fullmatch("[1-9][0-9]{0,19}", ids[0]):
                return _TRACK + ids[0]
        match = re.fullmatch(r"/(?:qishui/share/)?track/([1-9][0-9]{0,19})/?", parts.path)
        if match:
            return _TRACK + match[1]
        raise ValueError("需要汽水音乐单曲链接，不支持歌单或视频")
    raise ValueError("汽水音乐短链跳转过多")


def stem(url: str) -> str:
    if not re.fullmatch(re.escape(_TRACK) + r"[1-9][0-9]{0,19}", url):
        raise ValueError("汽水音乐曲目编号无效")
    return "qishui-" + url[len(_TRACK):]


def _seconds(value):
    if type(value) not in (int, float) or not 0 <= value <= 86400 or not math.isfinite(value):
        raise ValueError("汽水音乐时长无效")
    return float(value)


def resolve(url: str) -> tuple[str, float]:
    track_id = stem(url).removeprefix("qishui-")
    page = _request("music.douyin.com", "/qishui/share/track?track_id=" + track_id, short=False)
    match = re.search(r"\b_ROUTER_DATA\s*=\s*(?=\{)", page)
    if not match:
        raise ValueError("汽水音乐分享页没有单曲信息")
    try:
        router, _ = json.JSONDecoder().raw_decode(page, match.end())
        data = router["loaderData"]["track_page"]["audioWithLyricsOption"]
    except (ValueError, TypeError, KeyError, RecursionError):
        raise ValueError("无法解析汽水音乐公开分享页") from None
    if (not isinstance(data, dict) or str(data.get("track_id")) != track_id
            or data.get("status_code") != 0 or data.get("hasCopyright") is not True
            or data.get("encrypt") is not False or data.get("group_playable_level") != "free"):
        raise ValueError("汽水音乐未提供可公开播放的未加密音源")
    duration = _seconds(data.get("duration"))
    start = _seconds(data.get("previewStart", 0))
    end = _seconds(data.get("previewEnd", duration))
    available = _seconds(data.get("offsetDuration", duration))
    if not duration or start or min(end, available) + 0.5 < duration:
        raise ValueError("汽水音乐仅提供试听片段")
    media = data.get("url")
    if not isinstance(media, str) or not re.fullmatch(
            r"https://[a-zA-Z0-9-]+\.douyinvod\.com/[!-~]+", media) or "\\" in media:
        raise ValueError("汽水音乐未返回可信的音频地址")
    return media, duration
