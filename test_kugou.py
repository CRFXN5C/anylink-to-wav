# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
"""Offline tests for the KuGou adapter. No account or network required."""
import json
import unittest
from unittest.mock import patch

import kugou


TRACK = "0123456789ABCDEF" * 2
SONG = "https://www.kugou.com/song/#hash=" + TRACK
PAGE = 'var dataFromSmarty = [{"hash":"' + TRACK + '"}];'
AUDIO = "https://sharefs.kugou.com/audio/full/song.mp3"


class KugouTests(unittest.TestCase):
    @patch.object(kugou, "_request")
    def test_hash_forms_and_stem(self, fetch):
        for url in (SONG.lower(), SONG + "&album_id=123", SONG.replace("#", "?")):
            self.assertEqual(kugou.canonical(url), SONG)
        self.assertEqual(kugou.stem(SONG), "kugou-" + TRACK.lower())
        fetch.assert_not_called()

    @patch.object(kugou, "_request", return_value=("", PAGE))
    def test_share_tracking_is_removed(self, fetch):
        for url in ("https://www.kugou.com/share/abc123.html?other=1",
                    "https://m.kugou.com/share/song.html?chain=abc123&other=1"):
            self.assertEqual(kugou.canonical(url), SONG)
            fetch.assert_called_with("www.kugou.com", "/share/abc123.html?id=abc123")
        self.assertEqual(kugou.canonical("https://www.kugou.com/mixsong/123.html"), SONG)
        fetch.assert_called_with("www.kugou.com", "/mixsong/123.html")

    @patch.object(kugou, "_request")
    def test_reject_malformed_and_non_song_links(self, fetch):
        for url in (SONG + "&hash=" + TRACK, SONG.replace("https:", "http:"),
                    SONG.replace("www.", "account@www."), SONG.replace(".com", ".com.test"),
                    "https://m.kugou.com/share/song.html?chain=../other",
                    "https://www.kugou.com/songlist/list/"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                kugou.canonical(url)
        fetch.assert_not_called()

    @patch.object(kugou, "_request")
    def test_short_redirect_validation(self, fetch):
        url = "https://t1.kugou.com/abc123"
        fetch.return_value = (SONG, "")
        self.assertEqual(kugou.canonical(url), SONG)
        fetch.return_value = ("https://example.org/private", "")
        with self.assertRaises(ValueError):
            kugou.canonical(url)
        self.assertEqual(fetch.call_count, 2)
        fetch.return_value = (url, "")
        with self.assertRaises(ValueError):
            kugou.canonical(url)
        self.assertEqual(fetch.call_count, 6)

    @patch.object(kugou, "_request")
    def test_ignore_related_tracks_and_bad_pages(self, fetch):
        for data in ("", PAGE.replace("dataFromSmarty", "otherTracks"),
                     'dataFromSmarty = [{"hash":"x"}]', 'dataFromSmarty = [{},{}]',
                     'dataFromSmarty = [{'):
            fetch.return_value = ("", data)
            with self.assertRaises(ValueError):
                kugou.canonical("https://www.kugou.com/mixsong/abc.html")

    @patch.object(kugou, "_request")
    def test_public_full_track_only(self, fetch):
        data = dict(hash=TRACK, url=AUDIO, status=1, timeLength=123)
        fetch.return_value = ("", json.dumps(data))
        self.assertEqual(kugou.resolve(SONG), (AUDIO, 123.0))
        for override in (dict(hash="0" * 32), dict(status=0), dict(url=""),
                         dict(timeLength=0), dict(isFreePart=1), dict(timeLength="nan"),
                         dict(url=AUDIO.replace("/full/", "/preview/")),
                         dict(url=AUDIO.replace("https:", "http:")),
                         dict(url=AUDIO.replace(".com", ".com.test"))):
            fetch.return_value = ("", json.dumps(data | override))
            with self.subTest(fields=override), self.assertRaises(ValueError) as exc:
                kugou.resolve(SONG)
            self.assertNotIn(AUDIO, str(exc.exception))
