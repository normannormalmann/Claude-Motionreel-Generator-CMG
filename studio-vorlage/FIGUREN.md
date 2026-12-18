# Figuren und Illustrationen

Diese Datei gehört zum Motion Studio und wird bei jedem Update ersetzt. Sie gilt, sobald Menschen, Tiere, Maskottchen oder illustrierte Gegenstände (Häuser, Autos, Geräte) im Video vorkommen.

Ziel ist eine Illustration, wie sie eine Erklärfilm-Agentur liefern würde: erwachsen, mit Volumen und Details. Nicht das Ziel: Figuren aus Kreisen und Rechtecken, große Köpfe auf Stummelkörpern, flache Farben ohne Licht und Schatten. Das wirkt wie ein Kinderbuch, auch wenn der Stil „Cartoon“ heißt. Einen kindlichen Look nur, wenn die Person ihn ausdrücklich will.

## Eigene Figuren gehen vor

Liegen Figuren oder Illustrationen in `assets` (SVG oder PNG), benutze sie, statt neu zu zeichnen. Ein SVG mit getrennten Teilen (Kopf, Arme, Beine) lässt sich in Gelenken bewegen. Ein PNG bewegst du als Ganzes: verschieben, leicht drehen, skalieren, mit Tiefe (Parallaxe). Zerschneide kein PNG.

## Proportionen

- **Erwachsene:** 6 bis 7,5 Kopfhöhen. Stilisiert für Erklärfilme höchstens 5. Der Kopf ist schmaler als die Schultern, es gibt einen Hals.
- **Gesicht:** Die Augen sitzen etwa auf halber Kopfhöhe und sind klein im Verhältnis zum Kopf. Dazu gehören Augenbrauen, Lider, eine angedeutete Nase und ein Mund mit Ober- und Unterlippe. Die Augenbrauen tragen den Ausdruck.
- **Hände:** immer mit Fingern, mindestens vier angedeutet. Keine Kugeln oder Fäustlinge, außer der Stil verlangt sie.
- **Körper:** Taille, Ellbogen und Knie sind erkennbar. Arme reichen bis zur Mitte des Oberschenkels.
- **Vielfalt:** unterschiedliche Statur, Hauttöne, Frisuren und Kleidung. Klischees vermeiden.

## Pose

Eine steife, frontale Figur wirkt wie eine Schaufensterpuppe. Deshalb:

- **Dreiviertelansicht** statt frontal. Kopf und Körper leicht gegeneinander gedreht.
- **Gewicht auf einem Bein:** Hüfte und Schultern neigen sich gegeneinander. Das Standbein steht unter dem Kopf.
- **Arme nie ganz gestreckt:** Der Ellbogen bleibt leicht gebeugt, der Arm ist nicht länger als in Wirklichkeit. Hände machen eine Geste (zeigen, halten, offen erklären), statt nur herunterzuhängen.
- **Kopfneigung und Blick** zeigen, worauf es ankommt: Die Figur schaut auf das, worüber sie spricht, oder zur Kamera.
- **Asymmetrie:** Nie beide Arme oder Beine spiegelgleich.

## Aufbau in Schichten

Zeichne jede Fläche in mindestens drei Stufen:

1. **Grundfarbe:** die Fläche selbst.
2. **Schatten:** dieselbe Form auf der lichtabgewandten Seite. Etwa 15–25 % dunkler und leicht Richtung Blau oder Violett verschoben, nicht einfach grau.
3. **Licht:** ein schmaler, aufgehellter Streifen an der Kante zur Lichtquelle.

Weitere Regeln:
- **Eine Lichtquelle für alles**, zum Beispiel oben links. Figuren, Gebäude und Gegenstände werfen ihre Schatten in dieselbe Richtung.
- **Bodenschatten:** Unter jeder stehenden Figur liegt eine flache Ellipse mit 20–30 % Deckkraft. Ohne sie schweben Figuren.
- **Feine Struktur:** Ein leichtes Korn oder Papier per SVG-Filter (`feTurbulence`, sehr geringe Stärke) nimmt den sterilen Vektor-Look. Mit festem `seed`, damit jedes Bild gleich aussieht.

## Linie

- **Wechselnde Strichstärke:** Außenkontur kräftiger (etwa 2,5–3,5 px bei 1080 p), innere Linien wie Falten, Lider und Finger dünner (1–1,5 px).
- **Linienfarbe:** eine dunkle Variante der Fläche, nicht reines Schwarz. Ausnahme sind Stile mit schwarzer Tusche wie US-Comic, Manga und Holzschnitt.
- Runde Enden und Ecken (`stroke-linecap: round`, `stroke-linejoin: round`), außer der Stil verlangt Kanten.

## Details, die den Unterschied machen

- **Haare:** aus mehreren Strähnenformen mit einem Glanzstreifen, keine einzelne Kappe.
- **Kleidung:** Kragen, Nähte, Knöpfe und Taschen. Falten an Ellbogen, Knie, Taille und dort, wo Stoff gerafft ist.
- **Accessoires:** sparsam und passend zur Rolle, zum Beispiel Uhr, Brille, Mappe, Schlüsselbund.
- **Gebäude und Gegenstände:** Fensterrahmen und -sprossen, Dachkante und angedeutete Ziegel, Türklinke, Regenrinne, Pflanzen. Abnutzung nur andeuten.
- **Tiefe im Hintergrund:** drei Ebenen (vorne, Mitte, hinten). Je weiter hinten, desto heller, kontrastärmer und blasser. So wirkt das Bild räumlich statt wie eine Klebearbeit.

## Formen bauen

- Körper, Kleidung, Haare und Gebäude aus `<path>` mit Bézierkurven zeichnen. Kreise und Rechtecke nur für Pupillen, Knöpfe, Fensterscheiben und Ähnliches.
- **Formen mit Spannung:** Eine Seite gerade, die andere gewölbt, wirkt lebendig. Gleichmäßige Rundungen überall wirken weich und kindlich.
- **Silhouette prüfen:** Färbe die Figur gedanklich ganz schwarz. Ist die Haltung noch zu erkennen (Arme vom Körper gelöst, Kopf leicht gedreht)? Dann trägt die Pose.

## Bauen für Bewegung

Jede Figur ist ein `<g>` mit Untergruppen, die sich an ihren Gelenken drehen:

```html
<g id="paula" transform="translate(620 300)">
  <ellipse class="bodenschatten" cx="0" cy="410" rx="90" ry="14"/>
  <g class="bein-hinten">…</g>
  <g class="koerper">
    <g class="arm-hinten"><g class="oberarm">…<g class="unterarm">…<g class="hand">…</g></g></g></g>
    <g class="kopf"><g class="lid-links">…</g><g class="mund">…</g></g>
    <g class="arm-vorn">…</g>
  </g>
  <g class="bein-vorn">…</g>
</g>
```

- Drehen mit `rotate(winkel, x, y)` um den Gelenkpunkt: Hals, Schulter, Ellbogen, Handgelenk, Hüfte, Knie. Der Unterarm hängt im Oberarm, die Hand im Unterarm. So bewegt sich alles Darunterliegende mit.
- **Eine Figur, ein Bauplan:** Zeichne jede Figur einmal, als JavaScript-Funktion, die das SVG erzeugt, oder als `<symbol>`. Benutze sie in jeder Szene. Farben, Frisur und Kleidung stehen als Konstanten oben in der Datei. So sieht die Figur in jeder Szene gleich aus.
- **Ausdruck:** Blinzeln über das Lid (`scaleY`, alle 3–5 s für 0,15 s). Beim Sprechen wechseln zwei bis drei Mundformen. Augenbrauen heben oder senken für Freude, Zweifel und Überraschung.

## Bewegung von Figuren

Es gelten `tools/BEWEGUNG.md` und der Baukasten `tools/bewegung.js`, dazu:

- **Nachziehen:** Kopf, Hände und Haare folgen dem Körper 2–4 Bilder später und schwingen kurz nach. Daran erkennt man Gewicht.
- **Ausholen:** Vor einer großen Bewegung geht die Figur kurz in die Gegenrichtung, zum Beispiel in die Knie vor dem Sprung.
- **Atmen statt Erstarren:** Eine stehende Figur atmet ganz leicht (Oberkörper 1–1,5 % höher, Zeitraum 3–4 s) und blinzelt. Das sind die einzigen erlaubten Dauerbewegungen. Gegenstände stehen still.
- **Bögen:** Hände und Köpfe bewegen sich auf Bögen, nicht auf geraden Linien.
- Gehen nur, wenn es die Szene braucht. Ein schlechter Gehzyklus wirkt schlimmer als ein Schnitt auf die angekommene Figur.

## Comic-Stile

- **US-Comic:** schwarze Tusche mit kräftigen, schwellenden Linien, harte Schatten als schwarze Flächen, Rasterpunkte in den Mitteltönen.
- **Manga:** feine, gleichmäßige Linien, schlanke Proportionen, Rasterfolien (Punkt- und Linienraster) statt Verläufen. Größere Augen sind hier erlaubt, die Gesichter bleiben aber erwachsen.
- **Cartoon:** Übertreibung ist erwünscht (lange Beine, markante Nase), aber mit Volumen, Schatten und klarer Pose. Nicht verniedlichen.

## Prüfen

Sieh dir die Vorschlagsbilder und die Kontaktübersicht an und frage dich:

- Wirkt die Figur erwachsen? Hat sie Hals, Hände mit Fingern und erkennbare Gelenke?
- Steht sie lebendig (Dreiviertelansicht, Gewicht auf einem Bein, gebeugte Arme) statt steif und frontal?
- Hat jede Fläche Schatten und Licht, alles von derselben Lichtquelle?
- Gibt es Bodenschatten und Tiefe im Hintergrund?
- Wechselt die Linie in der Stärke?
- Sieht jede Figur in allen Szenen gleich aus?
- Bestehen Figuren aus Grundformen (Kreis-Kopf, Rechteck-Körper)? Dann neu zeichnen.

Ist eine Antwort „nein“, verbessere das Bild, bevor du es zeigst.
