# Bewegung gestalten

Ergänzt den Abschnitt „Bewegung“ in `STUDIO-REGELN.md`. Lies diese Datei, wenn du den Look festlegst – also vor dem Ablaufplan.
Bei Widersprüchen gilt `STUDIO-REGELN.md`. Rechne alles mit `tools/bewegung.js`.

## 1. Ein Bewegungscharakter pro Video

Lege ihn zusammen mit dem Look fest und nenne ihn im Ablaufplan in einem Satz („Bewegung: ruhig und hochwertig – lange, weiche Auftritte ohne Überschwingen“). Er folgt aus Stil, Marke und Thema.

| Charakter | Passt zu | Auftritt dauert | Kurve für fast alles | Überschwingen |
|---|---|---|---|---|
| Verspielt | Comic, Knete, Kinder, Papierschnitt | 0,35–0,6 s | `'back.out'` oder `'ueberschwung'` | sichtbar, 10–20 % |
| Hochwertig | Luxus, Architektur, ruhige Marken | 0,7–1,2 s | `[0.4, 0, 0.2, 1]` | keines |
| Sachlich | Erklärvideo, Daten, Unternehmen | 0,45–0,8 s | `'auftritt'` | höchstens angedeutet |
| Energisch | Sport, Events, Angebote, Social Media | 0,25–0,5 s | `'expo.out'` | am Hauptelement, 10–20 % (`'back.out'`) |

Daraus ergeben sich drei feste Größen für das ganze Video:

- **eine Hauptkurve** für die meisten Auftritte (Abgänge, Kamera und Farbwechsel behalten ihre eigene Kurve nach Rolle),
- **drei Dauern** (kurz für Kleinteile, normal für Elemente, lang für Szenenwechsel und Kamera),
- **ein Auftrittsmuster** (zum Beispiel: von unten einschieben und einblenden).

Abweichungen davon brauchen einen Grund im Bild. Größere Wege dauern länger als kleine: Ein Element, das über das halbe Bild fährt, bekommt die lange Dauer.

## 2. Choreografie

- **Das Wichtigste zuerst.** Das Hauptelement einer Szene tritt als Erstes auf, hat den größten Weg und die auffälligste Kurve. Alles andere ist in jeder Hinsicht leiser.
- **Eine Herkunft.** Die Elemente einer Szene kommen aus derselben Richtung oder vom selben Punkt. Gemischte Richtungen wirken unruhig.
- **Gegenbewegung.** Bewegt sich das Hauptelement, darf der Hintergrund leicht entgegenlaufen – mit einem Fünftel bis einem Drittel des Wegs. Das gibt Tiefe.
- **Nicht alles zugleich.** Ab vier Elementen ist höchstens die Hälfte gleichzeitig in Bewegung; die Einsätze überlappen sich (das nächste startet, wenn das vorige zu 30–50 % angekommen ist). Bei drei Elementen ist das erste angekommen, wenn das dritte startet.
- **Lange Wege brechen.** Kein Element fährt mehr als ein Drittel der Bildbreite auf gerader Linie mit einer Kurve. Gib ihm einen Bogen oder eine Zwischenstation in `B.spur`.
- **Gestaffelte Gruppen** teilen sich eine Kurve und unterscheiden sich nur im Startzeitpunkt. Die ganze Staffel ist nach höchstens 0,8 Sekunden gestartet. Das letzte Element darf als Schlusspunkt leicht überschwingen.
- **Reaktionen.** Löst etwas im Bild eine Folge aus (ein Aufprall, ein Klick des Zeigers), starten die Folgen 0,05–0,15 Sekunden danach und gehen vom Ort des Auslösers aus.

## 3. Aufbau einer Szene

| Teil | Anteil | Was passiert |
|---|---|---|
| Aufbau | 20–30 % | Elemente treten auf, die Szene steht |
| Kern | 30–40 % | die eine Bewegung, die die Aussage trägt |
| Ausklang | 30–40 % | Nachfolgendes setzt sich, Text steht zum Lesen |

- **Ausholen** vor einer großen Bewegung: 0,1–0,2 Sekunden ein kleines Stück in die Gegenrichtung (10–20 % des Wegs). Nur beim Hauptelement, nicht bei jedem Text.
- **Nachziehen:** Teile eines Elements (Schatten, Anhängsel, zweite Zeile) folgen 0,05–0,15 Sekunden später.
- **Atempause:** Nach dem Ausklang steht das Bild 0,2–0,4 Sekunden still, bevor die nächste Szene beginnt.
- **Zeigen statt verschieben.** Was erklärt wird, ist ein Gegenstand, der etwas tut – keine Kästchen mit Pfeilen. Zahlen, Balken und Zeiger lesen ihren Wert aus einer einzigen Rechnung, damit Anzeige und Bild immer zusammenpassen.
- **Nie springen.** Kein Wert geht in einem Bild von 0 auf 1. Auch ein Aufblitzen hat Anstieg und Abfall (`B.stoss`).

## 4. Welche Eigenschaft wofür

| Ziel | Hauptsächlich | Dazu |
|---|---|---|
| Auftritt, Abgang | Position | Deckkraft, leichte Größe |
| Betonung | Größe | kleine Drehung |
| Wechsel eines Zustands | Farbe, Deckkraft | – |
| Richtung, Ablauf | Position entlang eines Wegs | Drehung in Fahrtrichtung |
| Tiefe | Größe und Schatten | versetzte Geschwindigkeit der Ebenen |

Eine Eigenschaft wirkt direkt, zwei wirken ausgearbeitet, drei oder mehr schnell überladen. Wichtige Wechsel nie nur über die Deckkraft. Ortsbewegungen nie mit `'linear'`.

## 5. Woran man ein Einheitsvideo erkennt

Diese Dinge entstehen aus Gewohnheit, nicht aus dem Auftrag. Verwende sie nur, wenn der Auftrag, der Stil oder die Marke sie verlangt:

- Leuchtränder und Neon, unscharfe Farbkleckse im Hintergrund, Farbverlauf in der Schrift.
- Violett-blauer Verlauf auf dunklem Grund als Standardlook.
- Schwebende Partikel, Sternchen oder Punkte ohne Bedeutung.
- Drei gleiche Kacheln nebeneinander für drei Aussagen.
- Dauerbewegung: pulsierende Knöpfe, atmende Logos, kreisende Ringe.
- Jedes Element blendet auf dieselbe Weise von unten ein.
- Erfundene Angaben: runde Zahlen („10.000+ Kunden“, „99,9 %“), Gründungsjahre, Kundennamen, Zitate, Versionsnummern, Statuspunkte.
- Schmucktext ohne Aussage: nummerierte Überschriften („01 / Idee“), Wortreihen mit Punkten dazwischen, „Schritt 1, Schritt 2“ statt des Inhalts.
- Ein „Bildschirmfoto“ des Produkts, das nur aus grauen Kästen besteht.

Frage bei jedem Element: Welche Aussage des Auftrags trägt es? Gibt es keine, fliegt es raus.

## 6. Wenn es nicht gut aussieht

| Eindruck | Häufige Ursache | Abhilfe |
|---|---|---|
| hektisch | zu viel gleichzeitig, zu kurze Dauern | weniger zugleich bewegen, Dauern verlängern |
| hölzern | alles nacheinander, überall dieselbe Dauer | Einsätze überlappen, Dauer nach Weg staffeln |
| billig | alles gleichzeitig, lineare Kurven | staffeln, Kurven nach Rolle |
| unruhig | gemischte Richtungen, Dauerbewegung | eine Herkunft, Angekommenes steht still |
| schwammig | zu lange Dauern, Überschwingen überall | kürzen, Überschwingen nur am Schlusspunkt |
| beliebig | kein Hauptelement | eines größer, früher und auffälliger machen |

---
Quellen: Diese Regeln sind eigene Formulierungen. Sie stützen sich auf LottieFiles/motion-design-skill (MIT, Copyright (c) 2025 LottieFiles), auf die „Tells“ aus AThevon/genjutsu (MIT, Copyright (c) 2026 Adrien Thevon) und auf wheresryan22/anatomy (MIT, Copyright (c) 2026 Ryan).
