# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
"""Offline checks for platform routing, preview rejection and session boundaries."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import ncmwav as app

QQ = "https://y.qq.com/n/ryqq/songDetail/004Ti8rT003TaZ"
KG = "https://www.kugou.com/song/#hash=" + "AB" * 16
SODA = "https://music.douyin.com/qishui/share/track?track_id=12345"


class PlatformTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)

    def call(self, link, *opts):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = app.main([link, "--json", "--link-only", "-o", str(self.root), *opts])
        data = json.loads(out.getvalue())
        self.assertEqual(data["code"], rc)
        self.assertNotIn("private-marker", out.getvalue())
        return data

    def test_qq_aliases(self):
        mid = QQ.split("/")[-1]
        for link in (QQ, f"https://y.qq.com/n/yqq/song/{mid}.html",
                     f"https://i.y.qq.com/v8/playsong.html?songmid={mid}"):
            self.assertEqual(app.parse_link("分享 " + link), QQ)

    def test_qq_redirect(self):
        with patch("http.client.HTTPSConnection") as connect:
            res = connect.return_value.getresponse.return_value
            res.status = 302
            res.getheader.return_value = QQ + "?tracking=private-marker"
            self.assertEqual(app.parse_link("https://c6.y.qq.com/base/fcgi-bin/u?__=123abc"), QQ)
            res.getheader.return_value = "https://example.org/song"
            with self.assertRaises(app.Error):
                app.parse_link("https://c6.y.qq.com/base/fcgi-bin/u?__=123abc")
            self.assertEqual(connect.call_count, 2)

    def test_no_cross_platform_session(self):
        with patch.object(Path, "home", side_effect=AssertionError), patch.object(app, "run") as run:
            for url in [QQ, KG, SODA]:
                self.assertEqual(self.call(url, "--backend", "ncmctl")["code"], 2)
            for url in [KG, SODA, "https://music.163.com/song?id=1234"]:
                self.assertEqual(self.call(url, "--qq-session")["code"], 2)
            run.assert_not_called()

    def test_qq_backend(self):
        with patch.object(app, "run", side_effect=app.Error("unavailable", 4)) as run:
            with patch.object(Path, "home", side_effect=AssertionError):
                self.assertEqual(self.call(QQ + "?from=private-marker")["code"], 4)
            args = run.call_args.args[1]
            self.assertEqual(args[-1], QQ)
            self.assertNotIn("--cookies", args)
            with patch.object(Path, "home", return_value=self.root):
                self.assertEqual(self.call(QQ, "--qq-session")["code"], 4)
                self.assertEqual(run.call_count, 1)
                session = self.root / ".ncmwav" / "qq.cookies.txt"
                session.parent.mkdir()
                session.write_text("private-marker", encoding="ascii")
                self.assertEqual(self.call(QQ, "--qq-session")["code"], 4)
                self.assertEqual(run.call_args.args[1][:2], ["--cookies", str(session)])

    def test_output_and_dispatch(self):
        for url, name in [(QQ, "qq-004Ti8rT003TaZ"), (SODA, "qishui-12345"), (KG, "kugou-" + "ab"*16)]:
            def fake_convert(source, folder):
                wav = folder / "mock.wav"
                wav.write_bytes(b"mock")
                return wav, {}
            with patch.object(app, "download") as download, patch.object(app, "convert", fake_convert):
                result = self.call(url)
                self.assertEqual(result["file"], name + ".wav")
                self.assertEqual(download.call_args.args[0], url)

    def test_untrusted_cdn_redirect(self):
        with patch.object(app.soda, "resolve", return_value=("https://a.douyinvod.com/music", 120)), \
                patch("http.client.HTTPSConnection") as conn:
            res = conn.return_value.getresponse.return_value
            res.status = 302
            res.getheader.return_value = "https://a.douyinvod.com.example.org/private-marker"
            self.assertEqual(self.call(SODA)["code"], 4)
            self.assertEqual(conn.call_count, 1)

    def test_network_and_write_failures(self):
        with patch("http.client.HTTPSConnection", side_effect=TimeoutError):
            self.assertEqual(self.call("https://www.kugou.com/share/123.html")["code"], 4)
        with patch.object(app.soda, "resolve", return_value=("https://a.douyinvod.com/a", 40)), \
                patch("http.client.HTTPSConnection") as conn, patch.object(Path, "open", side_effect=PermissionError):
            conn.return_value.getresponse.return_value.status = 200
            self.assertEqual(self.call(SODA)["code"], 6)

    def test_preview(self):
        with patch.object(app.kugou, "resolve", return_value=("https://sharefs.kugou.com/a", 180)), \
                patch("http.client.HTTPSConnection") as conn, patch.object(app, "probe", return_value=(44100, 2, "mp3", 30)):
            reply = conn.return_value.getresponse.return_value
            reply.status = 200
            reply.getheader.return_value = "1"
            reply.read.side_effect = [b"x", b""]
            self.assertEqual(self.call(KG)["code"], 4)
            self.assertFalse(list(self.root.glob("*.wav")))
