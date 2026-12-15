"""Tests für den 3D-Baustein (tools/drei_d.py): three.js laden, prüfen, zu einem Skript zusammensetzen, rendern."""

import contextlib
import hashlib
import io
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "studio-vorlage"))

import drei_d  # noqa: E402

CORE = "const Alpha = 1;\nconst Beta = 2;\nexport { Alpha, Beta as Gamma };\n"
MODULE = ("import { Alpha, Gamma as G } from './three.core.js';\n"
          "export { Alpha, Gamma } from './three.core.js';\n"
          "const Sum = Alpha + G;\nexport { Sum, Sum as Total };\n")


def run(argv):
    output = io.StringIO()
    with contextlib.redirect_stdout(output), mock.patch.object(sys.stdout, "reconfigure", create=True), \
            mock.patch.object(sys.stderr, "reconfigure", create=True):
        code = drei_d.main(argv)
    return code, output.getvalue()


class BuildTests(unittest.TestCase):
    def test_modules_become_one_script_that_keeps_every_name(self):
        text = drei_d.build_classic(CORE, MODULE)
        self.assertTrue(text.startswith("/**\n * @license\n * three.js " + drei_d.THREE_VERSION))
        self.assertIn("SPDX-License-Identifier: MIT", text)
        self.assertNotIn("import ", text)
        self.assertNotIn("export ", text)
        self.assertIn("return {Alpha, Gamma: Beta};", text)
        self.assertIn("const {Alpha, Gamma: G} = __core;", text)
        self.assertIn("return Object.assign({Alpha: __core.Alpha, Gamma: __core.Gamma}, {Sum, Total: Sum});", text)

    def test_unexpected_layout_is_reported_instead_of_writing_a_broken_file(self):
        with self.assertRaises(drei_d.ThreeError):
            drei_d.build_classic("const a = 1;", MODULE)
        with self.assertRaises(drei_d.ThreeError):
            drei_d.build_classic(CORE, "export { a };")


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="cmg-3d-test-"))
        self.addCleanup(__import__("shutil").rmtree, self.dir, ignore_errors=True)
        self.target = self.dir / "three.js"
        self.sources = {"three.core.js": CORE.encode(), "three.module.js": MODULE.encode()}
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in self.sources.items()}
        patcher = mock.patch.dict(drei_d.FILES, hashes)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_install_writes_the_file_once_and_skips_the_download_afterwards(self):
        calls = []

        def fetch(name):
            calls.append(name)
            return self.sources[name]

        self.assertTrue(drei_d.install(self.target, fetch))
        self.assertIn("window.THREE", self.target.read_text(encoding="utf-8"))
        self.assertFalse(drei_d.install(self.target, fetch))
        self.assertEqual(sorted(calls), sorted(self.sources))
        self.assertEqual(list(self.dir.iterdir()), [self.target])

    def test_a_file_with_a_different_checksum_is_never_used(self):
        with self.assertRaises(drei_d.ThreeError) as caught:
            drei_d.install(self.target, lambda name: b"alert('fremd');")
        self.assertIn("stimmt nicht", str(caught.exception))
        self.assertFalse(self.target.exists())

    def test_an_older_or_foreign_file_is_replaced(self):
        self.target.write_text("/* three.js r100 */ window.THREE = {};", encoding="utf-8")
        self.assertTrue(drei_d.install(self.target, lambda name: self.sources[name]))
        self.assertTrue(drei_d.is_current(self.target))

    def test_a_cut_off_or_unreadable_file_is_rebuilt(self):
        drei_d.install(self.target, lambda name: self.sources[name])
        whole = self.target.read_bytes()
        for broken in (whole[:-20], b"\xff\xfe" + whole):
            self.target.write_bytes(broken)
            self.assertFalse(drei_d.is_current(self.target))
            self.assertTrue(drei_d.install(self.target, lambda name: self.sources[name]))
            self.assertEqual(self.target.read_bytes(), whole)

    def test_a_folder_that_cannot_be_written_gives_a_plain_message(self):
        with mock.patch.object(drei_d, "download", side_effect=lambda name: self.sources[name]):
            with mock.patch.object(drei_d.install, "__defaults__", (drei_d.download,)):
                code, output = run(["einrichten", "--ordner", str(self.dir / "gibt" / "es" / "nicht")])
        self.assertEqual(code, 1)
        self.assertIn("FEHLER three.js ließ sich nicht speichern", output)

    def test_missing_network_is_explained_in_plain_words(self):
        with mock.patch.object(drei_d.urllib.request, "urlopen", side_effect=urllib.error.URLError("kein Netz")):
            code, output = run(["einrichten", "--ordner", str(self.dir)])
        self.assertEqual(code, 1)
        self.assertIn("FEHLER three.js ließ sich nicht laden", output)
        self.assertFalse(self.target.exists())

    def test_only_the_checked_version_is_requested_over_https(self):
        seen = []

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self, _limit):
                return b"x"

        def fake(url, timeout):
            seen.append(url)
            return Response()

        with mock.patch.object(drei_d.urllib.request, "urlopen", side_effect=fake):
            drei_d.download("three.core.js")
        self.assertEqual(seen, ["https://raw.githubusercontent.com/mrdoob/three.js/{}/build/three.core.js".format(
            drei_d.THREE_VERSION)])

    def test_test_without_three_js_says_what_to_do(self):
        code, output = run(["test", "--ordner", str(self.dir)])
        self.assertEqual(code, 1)
        self.assertIn("einrichten", output)


@unittest.skipUnless(os.environ.get("CMG_STUDIO"), "CMG_STUDIO nicht gesetzt (Ordner eines installierten Studios)")
class RenderTests(unittest.TestCase):
    def test_installed_three_js_renders_the_same_picture_for_the_same_moment(self):
        target = Path(os.environ["CMG_STUDIO"]) / "tools" / "three.js"
        self.assertTrue(drei_d.is_current(target), "three.js fehlt oder ist veraltet: {}".format(target))
        self.assertTrue(drei_d.render_test(target))


if __name__ == "__main__":
    unittest.main()
