# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 anylink-to-wav contributors
"""Offline CLI tests using synthetic audio. No NetEase account required."""

import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import ncmwav


URL = "https://music.163.com/song?id=12345"
MARKER = "private-share-marker"


class LinkTests(unittest.TestCase):
    def test_share_text_is_canonicalized(self):
        for path in ("/song", "/#/song", "/m/song"):
            for host in ("music.163.com", "y.music.163.com"):
                text = f"分享歌曲 https://{host}{path}?id=12345&userid={MARKER} 来听听"
                with self.subTest(path=path, host=host):
                    self.assertEqual(ncmwav.parse_link(text), URL)

    def test_short_link_redirects_only_to_allowed_hosts(self):
        with patch("ncmwav.http.client.HTTPSConnection") as connect:
            response = connect.return_value.getresponse.return_value
            response.status = 302
            response.getheader.return_value = URL
            self.assertEqual(ncmwav.parse_link("https://163cn.tv/test"), URL)
            response.getheader.return_value = "https://example.org/song?id=12345"
            with self.assertRaises(ncmwav.Error):
                ncmwav.parse_link("https://163cn.tv/test")
            self.assertEqual(connect.call_count, 2)

    def test_preview_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "source.mp3").write_bytes(b"test")
            with patch.object(ncmwav, "run", return_value=b"197\n"), patch.object(
                ncmwav, "probe", return_value=(44100, 2, "mp3", 30)
            ), self.assertRaises(ncmwav.Error) as caught:
                ncmwav.download(URL, root, ncmwav.argparse.Namespace(backend="yt-dlp"))
            self.assertEqual(caught.exception.code, 4)

    def test_invalid_or_ambiguous_links(self):
        for text in (
            "https://music.163.com.example.org/song?id=12345",
            "https://music.163.com@example.org/song?id=12345",
            "https://music.163.com/song?id=abc",
            "https://music.163.com/playlist?id=12345",
            f"{URL}&uid=0,{URL}",
            f"{URL} https://music.163.com/song?id=67890",
        ):
            with self.subTest(text=text):
                with self.assertRaises(ncmwav.Error):
                    ncmwav.parse_link(text)


def ffmpeg(*args):
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", *args],
        check=True,
        stdout=subprocess.PIPE,
    ).stdout


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"),
    "Install FFmpeg and ffprobe to run audio tests",
)
class AudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "WAV 输出"
        self.track = self.root / "fixture.flac"
        ffmpeg(
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=32000:duration=1.25",
            "-ac", "2", self.track,
        )
        downloader = patch.object(ncmwav, "download", side_effect=self.fake_download)
        self.download = downloader.start()
        self.addCleanup(downloader.stop)

    def fake_download(self, url, folder, args):
        self.assertEqual(url, URL)
        return shutil.copyfile(self.track, folder / f"{MARKER}.flac")

    def cli(self, *inputs, stdin="", expected=0):
        out, err = io.StringIO(), io.StringIO()
        argv = [*inputs, "--json", "-o", str(self.output)]
        with patch("sys.stdin", io.StringIO(stdin)), redirect_stdout(out), redirect_stderr(err):
            code = ncmwav.main(argv)
        self.assertEqual(code, expected, msg=out.getvalue() + err.getvalue())
        self.assertNotIn(MARKER, out.getvalue() + err.getvalue())
        result = json.loads(out.getvalue())
        self.assertIs(result["ok"], expected == 0)
        return result

    def test_link_only_never_opens_local_paths(self):
        with patch.object(Path, "resolve", side_effect=AssertionError):
            self.cli("--link-only", stdin=str(self.track), expected=2)
        self.download.assert_not_called()

    def test_stdin_to_wav(self):
        result = self.cli(stdin=f"分享歌曲 {URL}&userid={MARKER}\n")
        self.download.assert_called_once()
        self.assertEqual(result["file"], "song-12345.wav")
        self.assertEqual(result["sample_rate"], 32000)
        self.assertEqual(result["channels"], 2)
        wav = self.output / result["file"]
        info = subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,sample_rate,channels", "-of", "json", wav,
        ])
        stream = json.loads(info)["streams"][0]
        self.assertEqual(stream["codec_name"], "pcm_s24le")
        self.assertEqual(int(stream["sample_rate"]), 32000)
        self.assertEqual(stream["channels"], 2)
        source = ffmpeg("-i", self.track, "-f", "s24le", "-")
        self.assertEqual(len(source), 40000 * 2 * 3)
        self.assertEqual(source, ffmpeg("-i", wav, "-f", "s24le", "-"))

    def test_local_file_and_repeated_output(self):
        before = self.track.read_bytes()
        self.assertEqual(self.cli(str(self.track))["file"], "fixture.wav")
        wav = self.output / "fixture.wav"
        original = wav.read_bytes()
        self.cli(str(self.track), expected=6)
        self.assertEqual(wav.read_bytes(), original)
        self.assertEqual(self.track.read_bytes(), before)
        self.download.assert_not_called()

    def test_damaged_audio_leaves_no_wav(self):
        broken = self.root / "broken.flac"
        broken.write_bytes(b"corrupt")
        self.cli(str(broken), expected=5)
        self.assertFalse(list(self.output.glob("*.wav")))
        self.assertEqual(broken.read_bytes(), b"corrupt")
        self.download.assert_not_called()

    def test_bad_input_never_reaches_downloader(self):
        self.cli(f"https://example.org/song?id=12345&userid={MARKER}", expected=2)
        self.download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
