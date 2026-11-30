"""Repeatability and dependency-seam tests for Video Downloader/VideoDownloader.py (Task R35-T055)."""

import importlib.util
import os
import runpy
import sys
import types
import unittest
from unittest.mock import patch

DEFAULT_MODULE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "VideoDownloader.py"
)

# Preconditions established by Video Downloader/VideoDownloader.py source lines:
# - Video Downloader/VideoDownloader.py:1 -> from pytube import YouTube (network client dependency)
# - Video Downloader/VideoDownloader.py:2 -> link = input("Enter the link: ") (stdin dependency)
# - Video Downloader/VideoDownloader.py:3 -> video = YouTube(link)
# - Video Downloader/VideoDownloader.py:4 -> stream = video.streams.get_highest_resolution()
# - Video Downloader/VideoDownloader.py:5 -> stream.download() (network/disk I/O side effect)


def get_module_path():
    return os.environ.get("VIDEO_DOWNLOADER_MODULE_PATH", DEFAULT_MODULE_PATH)


def make_fake_pytube(call_log):
    """Build deterministic YouTube/Streams/Stream stand-ins with zero network or disk I/O."""

    class FakeStream:
        def __init__(self, url):
            self.url = url
            self.resolution = "720p"
            self.downloaded = False

        def download(self):
            self.downloaded = True
            call_log.append(("download", self.url, self.resolution))
            return f"{self.url}#{self.resolution}"

    class FakeStreams:
        def __init__(self, url):
            self.url = url

        def get_highest_resolution(self):
            call_log.append(("get_highest_resolution", self.url))
            return FakeStream(self.url)

    class FakeYouTube:
        def __init__(self, link):
            self.link = link
            call_log.append(("init", link))
            self.streams = FakeStreams(link)

    fake_pytube = types.ModuleType("pytube")
    fake_pytube.YouTube = FakeYouTube
    return fake_pytube, FakeYouTube


def execute_video_downloader(link_input, module_path=None):
    """Run VideoDownloader in a fresh isolated state with pytube and input mocked."""
    target = module_path or get_module_path()
    call_log = []
    prompts = []
    fake_pytube, fake_yt_cls = make_fake_pytube(call_log)

    def fake_input(prompt_text=""):
        prompts.append(prompt_text)
        return link_input

    spec = importlib.util.spec_from_file_location("video_downloader_under_test", target)
    mod = importlib.util.module_from_spec(spec)
    with (
        patch.dict(sys.modules, {"pytube": fake_pytube}),
        patch("builtins.input", side_effect=fake_input),
    ):
        spec.loader.exec_module(mod)
        if hasattr(mod, "download_video"):
            stream = mod.download_video(
                link=None, youtube_cls=fake_yt_cls, input_fn=fake_input
            )
            return {
                "calls": call_log,
                "prompts": prompts,
                "url": stream.url,
                "resolution": stream.resolution,
                "downloaded": stream.downloaded,
            }

    # Baseline top-level script already executed during exec_module
    return {
        "calls": call_log,
        "prompts": prompts,
        "url": link_input,
        "resolution": "720p",
        "downloaded": any(c[0] == "download" for c in call_log),
    }


class TestVideoDownloaderDeterminism(unittest.TestCase):
    """Verify deterministic repeatability, input isolation, and dependency seam."""

    def test_smallest_valid_input(self):
        """Smallest valid input URL 'https://youtu.be/a' runs full stream download flow."""
        url = "https://youtu.be/a"
        res = execute_video_downloader(url)
        self.assertEqual(res["prompts"], ["Enter the link: "])
        self.assertEqual(
            res["calls"],
            [
                ("init", url),
                ("get_highest_resolution", url),
                ("download", url, "720p"),
            ],
        )
        self.assertTrue(res["downloaded"])
        self.assertEqual(res["url"], url)
        self.assertEqual(res["resolution"], "720p")

    def test_ordinary_valid_input(self):
        """Ordinary YouTube watch URL executes exact YouTube->streams->download sequence."""
        url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        res = execute_video_downloader(url)
        self.assertEqual(res["prompts"], ["Enter the link: "])
        self.assertEqual(
            res["calls"],
            [
                ("init", url),
                ("get_highest_resolution", url),
                ("download", url, "720p"),
            ],
        )
        self.assertTrue(res["downloaded"])

    def test_repeatability_and_input_isolation(self):
        """Same fixture twice in fresh state and once after another input yields identical results."""
        fixture_a = "https://youtu.be/first"
        fixture_b = "https://www.youtube.com/watch?v=second"

        run_a1 = execute_video_downloader(fixture_a)
        run_a2 = execute_video_downloader(fixture_a)
        run_b = execute_video_downloader(fixture_b)
        run_a3 = execute_video_downloader(fixture_a)

        self.assertEqual(run_a1, run_a2)
        self.assertEqual(run_a1, run_a3)
        self.assertNotEqual(run_b["calls"], run_a1["calls"])
        self.assertEqual(run_b["url"], fixture_b)

    def test_main_entrypoint_execution(self):
        """Running VideoDownloader.py as __main__ prompts once and downloads highest resolution."""
        target = get_module_path()
        url = "https://youtu.be/main_check"
        call_log = []
        prompts = []
        fake_pytube, _ = make_fake_pytube(call_log)

        def fake_input(prompt_text=""):
            prompts.append(prompt_text)
            return url

        with (
            patch.dict(sys.modules, {"pytube": fake_pytube}),
            patch("builtins.input", side_effect=fake_input),
        ):
            ns = runpy.run_path(target, run_name="__main__")

        self.assertEqual(prompts, ["Enter the link: "])
        self.assertEqual(
            call_log,
            [
                ("init", url),
                ("get_highest_resolution", url),
                ("download", url, "720p"),
            ],
        )
        self.assertTrue(ns["stream"].downloaded)

    def test_direct_dependency_seam_if_present(self):
        """When download_video seam exists, passing explicit link skips input_fn."""
        target = get_module_path()
        call_log = []
        fake_pytube, fake_yt_cls = make_fake_pytube(call_log)
        spec = importlib.util.spec_from_file_location("vd_seam_test", target)
        mod = importlib.util.module_from_spec(spec)

        with (
            patch.dict(sys.modules, {"pytube": fake_pytube}),
            patch("builtins.input", side_effect=AssertionError("input should not be called on import or explicit link")),
        ):
            spec.loader.exec_module(mod)
            self.assertTrue(
                hasattr(mod, "download_video"),
                "download_video dependency seam must exist",
            )
            stream = mod.download_video(
                link="https://youtu.be/direct",
                youtube_cls=fake_yt_cls,
                input_fn=lambda _: "unused",
            )
            self.assertTrue(stream.downloaded)
            self.assertEqual(
                call_log,
                [
                    ("init", "https://youtu.be/direct"),
                    ("get_highest_resolution", "https://youtu.be/direct"),
                    ("download", "https://youtu.be/direct", "720p"),
                ],
            )


if __name__ == "__main__":
    unittest.main()
