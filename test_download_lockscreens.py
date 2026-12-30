import logging
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from click.testing import CliRunner

# The command opens its log file at import time. Keep tests out of Pictures.
with patch("logging.FileHandler", return_value=logging.NullHandler()):
    from download_lockscreens import copy_lockscreen_images


class CopyLockscreenTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "source"
        self.source.mkdir()
        self.destination = Path(directory.name) / "destination"
        self.destination.mkdir()
        self.runner = CliRunner()

    def run_copy(self, split):
        return self.runner.invoke(copy_lockscreen_images, [
            "--source", str(self.source),
            "--destination", str(self.destination),
            "--split", str(split),
        ])

    def test_layouts_and_square_image(self):
        sizes = {"wide": (4, 3), "tall": (3, 4), "square": (3, 3)}
        for name in sizes:
            (self.source / name).write_bytes(name.encode())

        def read_dimensions(path):
            return SimpleNamespace(size=sizes[Path(path).name])

        with patch("download_lockscreens.Image.open", side_effect=read_dimensions):
            for split in (True, False):
                with self.subTest(split=split):
                    self.destination = self.destination.parent / str(split)
                    self.destination.mkdir()
                    if split:
                        for folder in ("desktop", "mobile"):
                            (self.destination / folder).mkdir()
                    result = self.run_copy(split)
                    self.assertEqual(result.exit_code, 0, result.exception)
                    files = {p.relative_to(self.destination): p.read_bytes()
                             for p in self.destination.rglob("*.jpg")}
                    self.assertEqual(files, {
                        Path("desktop" if split else "") / "desktop_wide.jpg": b"wide",
                        Path("mobile" if split else "") / "mobile_tall.jpg": b"tall",
                    })
                    self.assertEqual(len(list(self.source.iterdir())), 3)

    def test_missing_source(self):
        self.source.rmdir()
        result = self.run_copy(False)
        self.assertIsInstance(result.exception, ValueError)
        self.assertIn("Source does not exist", str(result.exception))

    def test_missing_destination(self):
        self.destination.rmdir()
        result = self.run_copy(False)
        self.assertIsInstance(result.exception, ValueError)
        self.assertIn("Destination does not exist", str(result.exception))
