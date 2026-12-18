"""Marken und Projekte im Studio: Schnittstellen, Ordner und Gesprächsliste."""

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_studio_app import ServerTestCase, studio_app  # noqa: E402

from claude_bridge import StudioBridge  # noqa: E402


class BrandTests(ServerTestCase):
    def brands(self):
        return json.loads(self.request("GET", "/api/brands")[1])

    def files(self):
        return json.loads(self.request("GET", "/api/files")[1])

    def create(self, name):
        return self.request("POST", "/api/brands/create", body={"name": name})

    def chat(self, message, project=None):
        body = {"message": message} if project is None else {"message": message, "project": project}
        status, data, _ = self.request("POST", "/api/chat", body=body)
        if status == 200:
            self.wait_until_idle()
        return status, json.loads(data)

    def test_general_is_the_start(self):
        self.assertEqual(self.brands(), {"brands": [], "current": None, "projects": []})
        self.assertEqual(self.files()["files_dir"], "assets")

    def test_new_brand_is_created_and_chosen(self):
        status, data, _ = self.create("  Kunde   B ")
        self.assertEqual((status, json.loads(data)["current"]), (200, "Kunde B"))
        self.assertTrue((self.studio / "Marken" / "Kunde B" / "Dateien").is_dir())
        self.assertEqual(self.brands()["brands"], ["Kunde B"])
        self.assertEqual(self.files()["files_dir"], "Marken/Kunde B/Dateien")
        status, data, _ = self.create("../weg")
        self.assertEqual(status, 400)
        self.assertIn("Buchstaben", json.loads(data)["error"])
        self.assertFalse((self.studio / "weg").exists())

    def test_named_project_keeps_videos_in_the_brand_folder(self):
        self.create("Kunde B")
        self.assertEqual(self.chat("Hallo", "Sommer Reel")[0], 200)
        project = self.studio / "Marken" / "Kunde B" / "Sommer Reel"
        self.assertTrue((project / "fake.mp4").is_file())
        self.assertTrue((project / "quellen").is_dir())
        (project / "quellen" / "textur.png").write_bytes(b"x")
        listing = self.files()
        self.assertEqual(listing["project"], "Sommer Reel")
        self.assertEqual([entry["name"] for entry in listing["exports"]], ["fake.mp4"])
        video = listing["exports"][0]
        self.assertEqual(video["url"], "/media/Marken/Kunde%20B/Sommer%20Reel/fake.mp4")
        status, body, _ = self.request("GET", video["url"])
        self.assertEqual((status, len(body)), (200, 2048))
        self.assertEqual(self.brands()["projects"], ["Sommer Reel"])

    def test_ai_learns_the_folders_of_the_brand(self):
        self.create("Kunde B")
        self.chat("Zeig die umgebung", "Reel")
        texts = [item.get("text", "") for item in self.server.bridge.items]
        self.assertTrue(any(text.endswith("dateien=Marken/Kunde B/Dateien") for text in texts), texts)

    def test_existing_project_is_continued_and_bad_names_are_refused(self):
        self.create("Kunde B")
        self.chat("Erstes", "Sommer Reel")
        self.request("POST", "/api/reset", body={})
        self.chat("Zweites", "sommer reel")
        self.assertEqual(self.server.bridge.folder, "Sommer Reel")
        self.request("POST", "/api/reset", body={})
        status, data = self.chat("Drittes", "../geheim")
        self.assertEqual(status, 400)
        self.assertIn("Projektname", data["error"])
        self.assertFalse(self.server.bridge.items)

    def test_project_name_is_optional(self):
        self.create("Kunde B")
        self.chat("Ein Intro ohne Namen")
        folder = self.server.bridge.folder
        self.assertTrue(folder.endswith("_Ein-Intro-ohne-Namen"), folder)
        self.assertTrue((self.studio / "Marken" / "Kunde B" / folder / "fake.mp4").is_file())

    def test_uploads_and_open_folder_follow_the_brand(self):
        self.create("Kunde B")
        status, _, _ = self.request("POST", "/api/upload", body=b"logo",
                                    headers={"X-Filename": "logo.png", "Content-Type": "application/octet-stream"})
        self.assertEqual(status, 200)
        self.assertEqual((self.studio / "Marken" / "Kunde B" / "Dateien" / "logo.png").read_bytes(), b"logo")
        self.assertFalse((self.studio / "assets" / "logo.png").exists())
        assets = self.files()["assets"]
        self.assertEqual([(a["name"], a["url"]) for a in assets], [("logo.png", "/media/Marken/Kunde%20B/Dateien/logo.png")])
        opened = []
        with mock.patch.object(studio_app.ps, "open_in_file_manager", opened.append):
            self.request("POST", "/api/open", body={"target": "assets"})
            self.chat("Intro", "Reel")
            self.request("POST", "/api/open", body={"target": "conversation"})
        self.assertEqual(opened, [self.studio / "Marken" / "Kunde B" / "Dateien",
                                  self.studio / "Marken" / "Kunde B" / "Reel"])

    def test_switching_brands_keeps_conversations_apart(self):
        self.chat("Allgemeines Gespräch")
        self.create("Kunde B")
        self.assertEqual(self.server.bridge.items, [])
        self.chat("Gespräch für Kunde B", "Reel")
        titles = [c["title"] for c in json.loads(self.request("GET", "/api/conversations")[1])["conversations"]]
        self.assertEqual(titles, ["Gespräch für Kunde B"])
        status, _, _ = self.request("POST", "/api/brand", body={"name": None})
        self.assertEqual(status, 200)
        self.assertIsNone(self.brands()["current"])
        titles = [c["title"] for c in json.loads(self.request("GET", "/api/conversations")[1])["conversations"]]
        self.assertEqual(titles, ["Allgemeines Gespräch"])
        self.assertEqual(self.request("POST", "/api/brand", body={"name": "Fehlt"})[0], 400)
        # Ein geöffnetes Gespräch bringt seine Marke mit.
        other = json.loads(self.request("GET", "/api/conversations")[1])["conversations"][0]
        self.request("POST", "/api/brand", body={"name": "kunde b"})
        listing = json.loads(self.request("GET", "/api/conversations")[1])["conversations"]
        self.request("POST", "/api/conversations/open", body={"id": listing[0]["id"]})
        self.assertEqual(self.brands()["current"], "Kunde B")
        self.assertEqual(self.server.bridge.folder, "Reel")
        self.assertNotEqual(listing[0]["id"], other["id"])

    def test_brand_and_project_survive_a_restart(self):
        self.create("Kunde B")
        self.chat("Intro", "Reel")
        again = StudioBridge(self.studio, self.data)
        self.assertEqual((again.brand, again.folder), ("Kunde B", "Reel"))
        state = json.loads(self.request("GET", "/api/state?from=0")[1])
        self.assertEqual((state["brand"], state["project"]), ("Kunde B", "Reel"))

    def test_media_outside_the_brand_folders_stays_closed(self):
        (self.studio / "tools").mkdir()
        (self.studio / "tools" / "geheim.png").write_bytes(b"x")
        for path in ("/media/Marken/../tools/geheim.png", "/media/Marken/%2e%2e/tools/geheim.png"):
            self.assertEqual(self.request("GET", path)[0], 404, path)


class BrandEdgeTests(ServerTestCase):
    def test_many_general_conversations_do_not_hide_those_of_a_brand(self):
        bridge = self.server.bridge
        workspace_brand = "Kunde B"
        self.request("POST", "/api/brands/create", body={"name": workspace_brand})
        bridge.archive.save({"id": "alt-marke", "items": [{"kind": "user", "text": "Altes Markengespräch"}],
                             "sessions": {}, "folder": None, "updated": 1, "brand": workspace_brand})
        for number in range(120):
            bridge.archive.save({"id": "allg-{}".format(number), "items": [{"kind": "user", "text": "x"}],
                                 "sessions": {}, "folder": None, "updated": 1000 + number, "brand": None})
        titles = [c["title"] for c in json.loads(self.request("GET", "/api/conversations")[1])["conversations"]]
        self.assertEqual(titles, ["Altes Markengespräch"])

    def test_conversation_of_a_deleted_brand_gets_a_fresh_folder(self):
        import shutil
        self.request("POST", "/api/brands/create", body={"name": "Weg"})
        self.request("POST", "/api/chat", body={"message": "Hallo", "project": "Intro"})
        self.wait_until_idle()
        conversation = self.server.bridge.conversation_id
        self.request("POST", "/api/brand", body={"name": None})
        shutil.rmtree(self.studio / "Marken" / "Weg")
        self.request("POST", "/api/conversations/open", body={"id": conversation})
        self.assertIsNone(self.server.bridge.brand)
        self.assertIsNone(self.server.bridge.folder)

    def test_brand_cannot_be_created_or_switched_while_busy(self):
        self.server.bridge.busy = True
        try:
            self.assertEqual(self.request("POST", "/api/brands/create", body={"name": "Neu"})[0], 409)
            self.assertEqual(self.request("POST", "/api/brand", body={"name": None})[0], 409)
        finally:
            self.server.bridge.busy = False
        self.assertFalse((self.studio / "Marken" / "Neu").exists())

    def test_own_files_in_a_folder_named_quellen_stay_visible(self):
        (self.studio / "assets" / "quellen").mkdir()
        (self.studio / "assets" / "quellen" / "bild.png").write_bytes(b"x")
        self.assertEqual([a["name"] for a in json.loads(self.request("GET", "/api/files")[1])["assets"]],
                         ["quellen/bild.png"])

    def test_saved_folder_names_of_fixed_subfolders_are_ignored(self):
        for name in ("Dateien", "quellen", "CON"):
            self.assertFalse(StudioBridge._valid_folder(name), name)
        self.assertTrue(StudioBridge._valid_folder("20261218-1200_Intro"))


class BrandBrowserTests(ServerTestCase):
    def test_brand_and_project_are_chosen_in_the_studio(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Playwright nicht installiert")
        wait = 20_000
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page(locale="de-DE")
                page.on("dialog", lambda dialog: dialog.accept("Kunde B"))
                page.goto(self.server.launch_url)
                page.locator("#brand option[value='']").wait_for(state="attached", timeout=wait)
                page.select_option("#brand", ":neu")
                page.locator("#files-brand").filter(has_text="Kunde B").wait_for(timeout=wait)
                self.assertEqual(page.locator("#brand").input_value(), "Kunde B")
                page.locator("#project").fill("Sommer Reel")
                page.locator("#prompt").fill("Hallo")
                page.get_by_role("button", name="Senden").click()
                page.locator(".done-note").wait_for(timeout=wait)
                page.locator("#project-current").filter(has_text="Projekt: Sommer Reel").wait_for(timeout=wait)
                self.assertTrue(page.locator("#project-field").is_hidden())
                page.locator("#videos video").wait_for(state="attached", timeout=wait)
                self.assertIn("/media/Marken/Kunde%20B/Sommer%20Reel/", page.locator("#videos video").get_attribute("src"))
                self.assertTrue((self.studio / "Marken" / "Kunde B" / "Sommer Reel" / "fake.mp4").is_file())
                # Zurück zu „Allgemein“: neues Gespräch, Projektfeld wieder offen und leer.
                page.select_option("#brand", "")
                page.locator("#project-field").wait_for(timeout=wait)
                self.assertEqual(page.locator("#project").input_value(), "")
                self.assertEqual(page.locator(".msg-user").count(), 0)
                self.assertEqual(page.locator("#files-brand").inner_text(), "")
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main()
