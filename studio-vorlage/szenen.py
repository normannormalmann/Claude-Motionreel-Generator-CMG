"""Szenen eines Videos für die Zeitleiste im Studio.

tools/rendern.py legt neben jedes Video eine Datei <name>.szenen.json: welche Szene wann läuft,
was darin gesprochen wird und welche Texte im Bild stehen. Das Studio zeigt daraus eine Zeitleiste,
auf der die Person genau die Stelle auswählt, die sich ändern soll.

Woher die Szenen kommen:
  1. window.SZENEN = [{name: 'Intro', start: 0}, {name: 'Produkt', start: 4.5}]  (in der Animation)
  2. sonst aus der Zeitleiste der Sprecherstimme (Überschriften "# Szene …" im Sprechertext)
"""

import json
from pathlib import Path

SUFFIX = ".szenen.json"
MAX_SCENES = 60
MAX_NAME_CHARS = 80
MAX_SPOKEN_CHARS = 400
MAX_TEXTS = 12
MAX_TEXT_CHARS = 80
MIN_TEXT_CHARS = 2
SUBTITLE_WORDS = 3  # ab so vielen Wörtern gilt ein mitgesprochener Text als Untertitel
MIN_SCENE_SECONDS = 0.05
SAMPLE_POINTS = (0.3, 0.6, 0.9)  # Stellen innerhalb einer Szene, an denen die Texte im Bild gelesen werden
VISIBLE_OPACITY = 0.6

PAGE_SCENES = """
() => {
  const number = (value) => (typeof value === 'number' && Number.isFinite(value) ? value : null);
  const own = Array.isArray(window.SZENEN) ? window.SZENEN.map((s) => (
    { name: String((s && s.name) || ''), start: number(s && s.start) })) : null;
  const timeline = window.ZEITLEISTE && Array.isArray(window.ZEITLEISTE.abschnitte)
    ? window.ZEITLEISTE.abschnitte.filter((a) => a && typeof a === 'object').map((a) => (
      { szene: String(a.szene || ''), text: String(a.text || ''), start: number(a.start), ende: number(a.ende) }))
    : null;
  return { szenen: own, abschnitte: timeline };
}
"""

VISIBLE_TEXTS = """
(minOpacity) => {
  const opacityOf = (element) => {
    let opacity = 1;
    for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.display === 'none' || style.visibility === 'hidden') return 0;
      opacity *= parseFloat(style.opacity);
    }
    return opacity;
  };
  // Wort für Wort eingeblendete Titel bestehen aus vielen Elementen: Die sichtbaren Wörter eines
  // Absatzes (oder eines SVG-Texts) gehören zusammen.
  const blockOf = (element) => {
    const svgText = element.closest('text');
    if (svgText) return svgText;
    let node = element;
    while (node.parentElement && node !== document.body && getComputedStyle(node).display.startsWith('inline')) {
      node = node.parentElement;
    }
    return node;
  };
  const blocks = new Map();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.nodeValue.replace(/\\s+/g, ' ').trim();
    const element = node.parentElement;
    if (!text || !element || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(element.tagName)) continue;
    if (opacityOf(element) < minOpacity) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rect = range.getBoundingClientRect();
    if (rect.width < 1 || rect.height < 1 || rect.right < 0 || rect.bottom < 0
        || rect.left > innerWidth || rect.top > innerHeight) continue;
    const block = blockOf(element);
    blocks.set(block, (blocks.get(block) || []).concat(text));
  }
  return Array.from(blocks.values(), (words) => words.join(' '));
}
"""


def clean(text, limit):
    return " ".join(str(text).split())[:limit]


def bounded(scenes, duration):
    """Sortiert die Szenen, lässt jede bis zum Beginn der nächsten laufen und verwirft Unbrauchbares."""
    starts = sorted((scene for scene in scenes if scene["start"] is not None and 0 <= scene["start"] < duration),
                    key=lambda scene: scene["start"])[:MAX_SCENES]
    result = []
    for index, scene in enumerate(starts):
        end = starts[index + 1]["start"] if index + 1 < len(starts) else duration
        if end - scene["start"] < MIN_SCENE_SECONDS:
            continue
        result.append({"name": clean(scene["name"], MAX_NAME_CHARS) or "Szene {}".format(len(result) + 1),
                       "start": round(scene["start"], 3), "ende": round(end, 3),
                       "sprechertext": [], "texte": []})
    if result:
        result[0]["start"] = 0.0  # die erste Szene beginnt mit dem Video
    return result


def scenes_from_sections(sections):
    """Szenen aus der Zeitleiste der Stimme: Jede Überschrift beginnt eine Szene, kurz bevor ihr erster Satz fällt."""
    scenes, previous_end = [], 0.0
    for section in sections:
        if section["start"] is None:
            continue
        if not scenes or section["szene"] != scenes[-1]["name"]:
            # Der Schnitt liegt in der Sprechpause zwischen zwei Szenen.
            scenes.append({"name": section["szene"], "start": (previous_end + section["start"]) / 2 if scenes else 0.0})
        previous_end = section["ende"] if section["ende"] is not None else section["start"]
    return scenes


def build_scenes(page_data, duration):
    """Szenen mit Sprechertext aus dem, was die Seite liefert (PAGE_SCENES). Leere Liste, wenn es keine gibt."""
    page_data = page_data if isinstance(page_data, dict) else {}
    sections = [section for section in page_data.get("abschnitte") or [] if isinstance(section, dict)]
    own = [scene for scene in page_data.get("szenen") or [] if isinstance(scene, dict)]
    # Eigene Szenen der Animation gehen vor; sind sie alle unbrauchbar, gelten die der Sprecherstimme.
    scenes = bounded(own, duration) or bounded(scenes_from_sections(sections), duration)
    for section in sections:
        start = section.get("start")
        home = next((scene for scene in scenes if start is not None and scene["start"] <= start < scene["ende"]), None)
        text = clean(section.get("text", ""), MAX_SPOKEN_CHARS)
        if home and text:
            home["sprechertext"].append(text)
    return scenes


def without_spoken(texts, spoken):
    """Texte im Bild ohne Untertitel: Was nur den Sprechertext wiederholt, steht schon unter „Gesprochen“."""
    narration = " ".join(spoken).lower()
    result = []
    for text in (clean(text, MAX_TEXT_CHARS) for text in texts):
        # Ein einzelnes Wort, das auch gesprochen wird, ist meist ein Titel im Bild und bleibt.
        is_subtitle = len(text.split()) >= SUBTITLE_WORDS and text.lower() in narration
        if len(text) < MIN_TEXT_CHARS or text in result or is_subtitle:
            continue
        result.append(text)
    return result[:MAX_TEXTS]


def collect_texts(page, scenes, seek):
    """Liest an mehreren Stellen jeder Szene, welche Texte gut sichtbar im Bild stehen."""
    for scene in scenes:
        found = []
        for point in SAMPLE_POINTS:
            page.evaluate(seek, scene["start"] + (scene["ende"] - scene["start"]) * point)
            found += page.evaluate(VISIBLE_TEXTS, VISIBLE_OPACITY)
        scene["texte"] = without_spoken(found, scene["sprechertext"])
    return scenes


def sidecar(video):
    video = Path(video)
    return video.with_name(video.stem + SUFFIX)


def write(video, duration, scenes):
    """Schreibt die Szenendatei neben das Video – oder entfernt eine veraltete, wenn es keine Szenen gibt."""
    target = sidecar(video)
    if not scenes:
        target.unlink(missing_ok=True)
        return None
    target.write_text(json.dumps({"dauer": round(duration, 3), "szenen": scenes}, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    return target
