# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
"""Qishui public links and preview checks, without network requests."""
import json
import unittest
from unittest.mock import patch

import soda


TRACK = "https://music.douyin.com/qishui/share/track?track_id=123456"
SHORT = "https://qishui.douyin.com/s/abcD-3/"


def page(**overrides):
    data = dict(track_id="123456", status_code=0, hasCopyright=True, encrypt=False,
                group_playable_level="free", previewStart=0, previewEnd=133.867,
                duration=133.867, url="https://v5-luna.douyinvod.com/audio")
    data.update(overrides)
    router = {"loaderData": {"track_page": {"audioWithLyricsOption": data}}}
    return "<script>_ROUTER_DATA = " + json.dumps(router) + ";</script>"


class QishuiTests(unittest.TestCase):
    def test_share_and_short_link(self):
        self.assertEqual(soda.canonical(TRACK + "&from=discard"), TRACK)
        self.assertEqual(soda.canonical("https://music.douyin.com/track/123456"), TRACK)
        self.assertEqual(soda.stem(TRACK), "qishui-123456")
        with patch.object(soda, "_request", return_value=TRACK + "&from=discard") as get:
            self.assertEqual(soda.canonical(SHORT + "?from=discard"), TRACK)
            get.assert_called_once_with("qishui.douyin.com", "/s/abcD-3/", short=True)

    def test_denied_redirects(self):
        for target in ("https://example.org/", TRACK.replace("music.", "user@music."),
                       TRACK.replace("https:", "http:"), TRACK + "&track_id=789",
                       TRACK.replace("track?", "ugc_video?"), TRACK.replace("123456", "../a")):
            with self.subTest(target=target), patch.object(soda, "_request", return_value=target) as get:
                with self.assertRaises(ValueError):
                    soda.canonical(SHORT)
                self.assertEqual(get.call_count, 1)
        with patch.object(soda, "_request", return_value=SHORT) as get:
            with self.assertRaises(ValueError):
                soda.canonical(SHORT)
            self.assertEqual(get.call_count, 4)

    def test_full_track(self):
        with patch.object(soda, "_request", return_value=page()):
            self.assertEqual(soda.resolve(TRACK), ("https://v5-luna.douyinvod.com/audio", 133.867))

    def test_reject_unavailable_media(self):
        for overrides in (dict(duration=0), dict(duration=float("nan")), dict(track_id="987"),
                          dict(status_code=403), dict(hasCopyright=False), dict(encrypt=True),
                          dict(group_playable_level="pay"), dict(previewEnd=30),
                          dict(previewStart=30), dict(offsetDuration=30),
                          dict(url="https://v5-luna.douyinvod.com.example.org/private"),
                          dict(url="https://example.org/private")):
            with self.subTest(overrides=overrides), patch.object(soda, "_request", return_value=page(**overrides)):
                with self.assertRaises(ValueError) as caught:
                    soda.resolve(TRACK)
                self.assertNotIn("private", str(caught.exception))

    def test_no_script_execution(self):
        for body in ("", "_ROUTER_DATA = {broken", "_ROUTER_DATA = null", "_ROUTER_DATA = {}"):
            with self.subTest(body=body), patch.object(soda, "_request", return_value=body):
                with self.assertRaises(ValueError):
                    soda.resolve(TRACK)


if __name__ == "__main__":
    unittest.main()
