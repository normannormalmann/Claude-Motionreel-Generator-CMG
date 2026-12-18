"""Tests für Marken und Projekte im Studio-Ordner (studio-app/workspace.py)."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "studio-app"))

import workspace  # noqa: E402
from workspace import Workspace  # noqa: E402


class NameTests(unittest.TestCase):
    def test_clean_names_keep_letters_digits_spaces_and_dashes(self):
        self.assertEqual(workspace.clean_name("  Kunde   B "), "Kunde B")
        self.assertEqual(workspace.clean_name("Bäckerei-Müller 2"), "Bäckerei-Müller 2")
        self.assertEqual(workspace.clean_name("Kapitalanlage_Reel"), "Kapitalanlage_Reel")

    def test_unsafe_names_are_rejected(self):
        for raw in ("", "   ", "../Cosona", "Cosona/Reel", "a\\b", "Korn & Krume", ".versteckt", "-start",
                    "CON", "nul", "x" * 41, None, 7, "Dateien", "quellen"):
            self.assertIsNone(workspace.clean_name(raw), raw)


class SpecialNameTests(unittest.TestCase):
    def test_windows_device_names_with_superscripts_and_ui_names_are_rejected(self):
        for name in ("COM¹", "lpt³", "COM0", "Allgemein", "allgemein"):
            self.assertIsNone(workspace.clean_name(name), name)

    def test_names_are_compared_without_case_and_unicode_form(self):
        self.assertEqual(workspace.clean_name("Cafe\u0301"), "Caf\u00e9")
        self.assertTrue(workspace.same_name("STRASSE", "Straße"))


class WorkspaceTests(unittest.TestCase):
    def test_instructions_ask_for_quotes_and_name_the_files_path(self):
        text = Workspace("Kunde B", "Sommer Reel").instructions()
        self.assertIn("Anführungszeichen", text)
        self.assertIn("../../../../Marken/Kunde B/Dateien/logo.png", text)
        self.assertIn("../../assets/logo.png", Workspace(None, "Intro").instructions())

    def test_general_workspace_keeps_the_old_folders(self):
        place = Workspace(None, "Reel")
        self.assertEqual(place.files_dir, "assets")
        self.assertEqual(place.results_dir, "exports/Reel")
        self.assertEqual(place.sources_dir, "projekte/Reel")
        self.assertEqual(place.files_media, ("assets", None))
        self.assertEqual(place.results_media, ("exports", "Reel"))
        self.assertEqual(place.tools_from_sources, "../../tools")

    def test_brand_workspace_keeps_everything_in_the_brand_folder(self):
        place = Workspace("Kunde B", "Sommer Reel")
        self.assertEqual(place.files_dir, "Marken/Kunde B/Dateien")
        self.assertEqual(place.results_dir, "Marken/Kunde B/Sommer Reel")
        self.assertEqual(place.sources_dir, "Marken/Kunde B/Sommer Reel/quellen")
        self.assertEqual(place.files_media, ("Marken", "Kunde B/Dateien"))
        self.assertEqual(place.results_media, ("Marken", "Kunde B/Sommer Reel"))
        self.assertEqual(place.tools_from_sources, "../../../../tools")

    def test_workspace_without_project_has_no_results(self):
        place = Workspace("Cosona", None)
        self.assertIsNone(place.results_dir)
        self.assertIsNone(place.sources_dir)
        self.assertIsNone(place.results_media)
        self.assertEqual(place.files_dir, "Marken/Cosona/Dateien")
        self.assertEqual(place.instructions(), "")

    def test_instructions_name_every_folder(self):
        text = Workspace("Cosona", "Reel").instructions()
        for part in ("„Cosona“", "„Reel“", "Marken/Cosona/Reel/", "Marken/Cosona/Reel/quellen/",
                     "Marken/Cosona/Dateien/", "../../../../tools/bewegung.js", "assets", "exports/<Gespräch>/"):
            self.assertIn(part, text)
        general = Workspace(None, "Reel").instructions()
        self.assertIn("exports/Reel/", general)
        self.assertIn("projekte/Reel/", general)
        self.assertIn("../../tools/bewegung.js", general)
        self.assertNotIn("Marken/", general)


class StudioFolderTests(unittest.TestCase):
    def setUp(self):
        self.studio = Path(tempfile.mkdtemp(prefix="cmg-marken-test-"))

    def tearDown(self):
        shutil.rmtree(self.studio, ignore_errors=True)

    def test_brands_are_created_listed_and_matched_without_case(self):
        self.assertEqual(workspace.list_brands(self.studio), [])
        self.assertEqual(workspace.create_brand(self.studio, " Kunde  B"), "Kunde B")
        self.assertEqual(workspace.create_brand(self.studio, "cosona"), "cosona")
        self.assertEqual(workspace.create_brand(self.studio, "COSONA"), "cosona")
        self.assertTrue((self.studio / "Marken" / "Kunde B" / "Dateien").is_dir())
        (self.studio / "Marken" / "datei.txt").write_text("x", encoding="utf-8")
        (self.studio / "Marken" / "Kaputt & Co").mkdir()
        self.assertEqual(workspace.list_brands(self.studio), ["cosona", "Kunde B"])
        self.assertEqual(workspace.find_brand(self.studio, "KUNDE b"), "Kunde B")
        self.assertIsNone(workspace.find_brand(self.studio, "Fehlt"))
        with self.assertRaises(workspace.WorkspaceError):
            workspace.create_brand(self.studio, "../weg")

    def test_projects_of_a_brand_and_of_general(self):
        workspace.create_brand(self.studio, "Cosona")
        for folder in ("Marken/Cosona/Reel A", "Marken/Cosona/Reel B/quellen", "exports/2026-12-01_1200_Alt",
                       "exports/Allgemeines Reel"):
            (self.studio / folder).mkdir(parents=True)
        self.assertEqual(workspace.list_projects(self.studio, "Cosona"), ["Reel A", "Reel B"])
        self.assertEqual(workspace.list_projects(self.studio, None), ["2026-12-01_1200_Alt", "Allgemeines Reel"])
        self.assertEqual(workspace.find_project(self.studio, "Cosona", "reel a"), "Reel A")
        self.assertIsNone(workspace.find_project(self.studio, "Cosona", "Neu"))


if __name__ == "__main__":
    unittest.main()
