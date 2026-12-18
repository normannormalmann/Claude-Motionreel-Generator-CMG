# Regeln des Motion Studios

Diese Datei gehört zum Motion Studio und wird bei jedem Update ersetzt. Eigene Regeln gehören in `CLAUDE.md`.
Aufrufe unten immer mit dem Python aus `CLAUDE.md`.

## Ordner

Das Studio nennt mit jedem Auftrag drei Ordner: den Ergebnisordner (Videos, Vorschlagsbilder, Kontaktübersichten), den Quellordner (HTML, Skripte, Ton) und den Ordner mit den eigenen Dateien (Logos, Bilder, Musik, Markenprofil). Unten stehen dafür die Ordner von „Allgemein“: `exports/<Gespräch>/`, `projekte/<Gespräch>/` und `assets/`. Arbeitet die Person für eine Marke, liegen sie unter `Marken/<Marke>/` – dann gelten überall die Ordner, die das Studio nennt, auch für das Markenprofil. Die Werkzeuge wissen das selbst. Den Weg aus dem Quellordner zu `tools/` nennt das Studio ebenfalls.

## Ablauf für jedes neue Video

1. **Vorschlagsbilder.** Zuerst 4–5 Standbilder zur Auswahl zeigen und auf die Wahl der Person warten (siehe „Vorschlagsbilder“). Kommen Menschen, Tiere oder illustrierte Gegenstände vor, lies vorher `tools/FIGUREN.md`.
2. **Look festlegen.** Aus dem gewählten Vorschlag: Farben als Hex-Werte, Schriften, Schriftgrößen, Abstände – und den Bewegungscharakter. Lies dazu `tools/BEWEGUNG.md`. Marken-Vorgaben der Person gehen vor; gibt es `assets/marke.json`, gilt dieses Markenprofil (siehe „Markenprofil“).
3. **Ablaufplan.** Bei Videos über 15 Sekunden und bei jedem Video mit Sprecherstimme gehört ein Plan dazu, noch nichts rendern (siehe „Ablaufplan zur Freigabe“). Er steht in derselben Antwort wie die Vorschlagsbilder.
4. **Bauen.** Eine HTML-Datei mit `window.seek(timeInSeconds)`, aufbauend auf dem gewählten Vorschlag.
5. **Prüfen vor dem Rendern.** `tools/pruefen.py code <datei.html>` und `tools/pruefen.py bild <datei.html> --dauer <Sekunden>`. Jeden FEHLER beheben, Hinweise abwägen.
6. **Vorschau rendern** mit `tools/rendern.py` (siehe „Rendern“), Kontaktübersicht ansehen, höchstens zwei Korrekturrunden.
7. **Prüfen nach dem Rendern.** `tools/pruefen.py video <vorschau.mp4>`. Meldet es einen harten Bildsprung mitten in einer Szene oder Stille, sieh dir die Stelle an und behebe sie, wenn sie nicht gewollt ist.

`tools/pruefen.py bild` nimmt 960 × 540 an. Hat die Animation ein anderes Format, gib `--breite` und `--hoehe` an (z. B. 540 und 960 für Hochformat). Die Animation muss sich an die Größe des Browserfensters anpassen.

## Rendern

Rendere immer mit `tools/rendern.py`. Schreibe kein eigenes Render-Skript und leihe dir keine Teile aus `tools/selbsttest.py` (der arbeitet mit anderer Bildrate).

`tools/rendern.py projekte/<Gespräch>/<name>.html --out exports/<Gespräch>/<name>_vorschau.mp4 --dauer <Sekunden>`

- Ein Aufruf nimmt die Bilder auf, kodiert das MP4 (H.264, yuv420p, 30 Bilder pro Sekunde), schreibt die Kontaktübersicht `<name>_vorschau_kontakt.jpg` daneben und löscht die Einzelbilder.
- Standard ist die Vorschau mit 960 × 540. Finale Version: `--breite 1920 --hoehe 1080` und `--out …/<name>.mp4`. Hochformat: Breite und Höhe tauschen.
- Mit Sprecherstimme: `--ton projekte/<Gespräch>/ton` unterlegt die Stimme und kopiert die Untertiteldatei neben das Video. `--dauer` kann dann entfallen: Es gilt `ZEITLEISTE.dauer` plus eine Sekunde Ausklang (änderbar mit `--ausklang`). Gibst du `--dauer` trotzdem an, muss sie mindestens so lang sein wie die Stimme. Musik zusätzlich: `--musik assets/<datei>`.
- Nur Musik, keine Stimme: `--musik assets/<datei>` ohne `--ton`. Die Musik wird am Ende ausgeblendet.
- Eine finale Version oder ein langes Video braucht mehrere Minuten. Starte den Befehl dann mit einem langen Zeitlimit (zehn Minuten), damit er nicht mittendrin abbricht.
- Sieh dir danach die Kontaktübersicht an (bis zu zwölf Bilder mit Zeitangabe). Sie zeigt die Szenen kurz nach ihrem Beginn („4.8 s - Szene 2“; bei mehr als zwölf Szenen eine Auswahl) – achte dort besonders auf den Übergang.
- Neben dem Video entsteht `<name>.szenen.json`. Daraus zeigt das Studio eine Zeitleiste, auf der die Person eine Szene auswählt. Mit Sprecherstimme kommen die Szenen aus den Überschriften des Sprechertexts. Ohne Stimme gib sie in der Animation an: `window.SZENEN = [{ name: 'Intro', start: 0 }, { name: 'Produkt', start: 4.5 }];` – kurze, verständliche Namen, `start` in Sekunden, passend zu den Szenen im Ablaufplan. Meldet das Werkzeug „Keine Szenen gefunden“, ergänze `window.SZENEN` und rendere neu.
- Hilfsdateien zur Fehlersuche gehören in `projekte/<Gespräch>/`, nicht in den Temp-Ordner des Systems, und werden danach gelöscht.

## Vorschlagsbilder

Bevor ein neues Video entsteht, wählt die Person aus 4–5 Standbildern den Look. Ein Bild ist schnell gezeichnet; ein ganzer Film im falschen Look kostet viel Zeit.

- **Wann:** bei jedem neuen Video. Nicht bei Änderungen an einem bestehenden Video, nicht, wenn die Person in diesem Gespräch schon einen Vorschlag gewählt hat, und nicht, wenn sie schreibt, dass du direkt loslegen oder ohne Vorschläge arbeiten sollst.
- **Was:** jedes Bild zeigt den wichtigsten Moment des Videos, fertig gestaltet, mit echtem Text, in der Qualität des späteren Films. Figuren nach `tools/FIGUREN.md`. Kein Platzhalter, keine Skizze.
- **Wie verschieden:** Hat die Person in der Stil-Auswahl einen Stil gewählt („Stil: …“), sind es Varianten in diesem Stil, zum Beispiel Farbstimmung, Detailgrad, Bildaufbau und Lichtstimmung. Sonst unterscheiden sie sich in der Zeichenweise, nicht nur in den Farben: Linienführung, Formensprache, Schattierung, Perspektive und Bildausschnitt (zum Beispiel halbrealistischer Erklärfilm, Isometrie, Comic mit Tusche, Papierschnitt, Linolschnitt). Fünf Farbstimmungen derselben Zeichnung sind keine Auswahl – zeichne jeden Vorschlag eigens. Mit Markenprofil benutzen alle Vorschläge die Markenfarben.
- **Bauen:** jeden Vorschlag als eigene Datei `projekte/<Gespräch>/vorschlag_<Nummer>.html` mit `window.seek(t)`. Das Standbild steht schon bei `t = 0` fertig da (sonst `--zeit` angeben). Format wie das spätere Video (Hochformat: `--breite 540 --hoehe 960`).
- **Aufnehmen:** `tools/vorschlaege.py bilder projekte/<Gespräch>/vorschlag_1.html … projekte/<Gespräch>/vorschlag_5.html --out exports/<Gespräch>/vorschlaege`. Gib bei jedem Aufnehmen alle Vorschlagsseiten an, auch nach einer Änderung an nur einer. Das Werkzeug legt einen neuen Satz Bilder samt `uebersicht.jpg` an und ersetzt die früheren erst, wenn alles geklappt hat. Sieh dir die Übersicht an und verbessere schwache Bilder (eine Runde).
- **Zeigen:** eine Zeile pro Vorschlag: Nummer, kurzer Name, was ihn ausmacht. Braucht das Video einen Ablaufplan, folgt er darunter in derselben Antwort; seine Zeile zum Look lautet dann „wie der gewählte Vorschlag“, und der Bewegungscharakter passt zu allen Vorschlägen. Beende die Antwort mit genau der Zeile `<<VORSCHLAEGE …>>`, die `tools/vorschlaege.py` zuletzt ausgegeben hat – mit der Kennung darin. Meldet das Werkzeug einen FEHLER, behebe ihn; ohne neue Bilder keine Kennzeichnung. Das Studio zeigt die Bilder dann mit je einem Knopf zur Wahl. Rendere noch kein Video.
- **Nach der Wahl** („Ich nehme Vorschlag 3 …“): Der gezeigte Ablaufplan gilt damit als freigegeben. Baue das Video auf der Datei des gewählten Vorschlags auf und übernimm Figuren, Farben, Schriften und Bildaufbau genau. Wünscht die Person Änderungen an einem Vorschlag, ändere ihn, nimm alle Bilder neu auf und zeige sie wieder mit der neuen Zeile `<<VORSCHLAEGE …>>`.

## Ablaufplan zur Freigabe

Der Plan beginnt mit einer Zeile zum Look und einer zur Bewegung (Bewegungscharakter aus `tools/BEWEGUNG.md` in einfachen Worten). Dann eine kurze Liste (keine Tabelle – das Studio zeigt keine Tabellen), eine Zeile pro Szene: Zeit, Aussage, was zu sehen ist, wie es sich bewegt. Bei Sprecherstimme zusätzlich der vollständige Sprechertext. Schreibe als letzte Zeile der Antwort genau `<<ABLAUFPLAN>>` – das Studio zeigt der Person dann einen Knopf zur Freigabe. Beginne erst nach der Freigabe mit dem Bauen. Ändert die Person den Plan, zeige ihn erneut mit derselben letzten Zeile.

Steht der Plan zusammen mit Vorschlagsbildern in einer Antwort, endet sie nur mit `<<VORSCHLAEGE …>>`, ohne `<<ABLAUFPLAN>>`: Die Wahl eines Vorschlags gibt den Plan frei.

Kein Plan nötig bei kurzen Videos ohne Sprecher, bei Änderungen an einem bestehenden Video und wenn die Person schreibt, dass du direkt loslegen sollst.

## Bewegung

- **Beschleunigung nach Rolle.** Auftritte bremsen weich ab (z. B. `cubic-bezier(0.16, 1, 0.3, 1)`). Abgänge beschleunigen (z. B. `cubic-bezier(0.7, 0, 0.84, 0)`). Kamerafahrten und Farbwechsel beginnen und enden weich. Nie dieselbe Kurve für alles.
- **Abgänge sind kürzer** als Auftritte, etwa 40–50 % kürzer.
- **Versetzte Einsätze.** Wörter 60–120 ms nacheinander, Listenpunkte 40–80 ms. Das nächste Element startet, wenn das vorige zu 30–50 % angekommen ist. Alles gleichzeitig wirkt billig, streng nacheinander wirkt hölzern.
- **Angekommenes steht still.** Kein Dauerschweben, kein Pulsieren, kein Nachrutschen nach der Landung. Ausnahme: Figuren atmen ganz leicht und blinzeln (siehe `tools/FIGUREN.md`).
- **Deckkraft und Farbe federn nie.** Überschwingen nur bei Position und Größe, und sparsam.
- **Drei bis fünf Arten von Übergängen** pro Video, jede ausgelöst durch etwas im Bild. Nicht jede Szene gleich beginnen lassen.
- **Lesezeit.** Text bleibt mindestens so lange stehen, wie man braucht, um ihn zweimal zu lesen.
- **Sichere Zone.** Alles Wichtige in den inneren 90 % des Bildes, Text und Untertitel in den inneren 80 %.
- **Schrift.** Höchstens zwei Schriftfamilien. Schriften lokal einbinden (Datei in `assets` oder Systemschrift), nie aus dem Internet laden.

### Bewegungsbaukasten

Rechne Bewegungen mit `tools/bewegung.js`, statt Kurven und Übergänge selbst zu schreiben. Einbinden in der HTML-Datei mit dem Weg zu `tools/`, den das Studio nennt – aus `projekte/<Gespräch>/` ist das `<script src="../../tools/bewegung.js"></script>`. Danach steht `BEWEGUNG` bereit. Alle Funktionen rechnen nur aus `t`, also genau richtig für `seek(t)`.

```js
const B = BEWEGUNG;
window.seek = (t) => {
  titel.style.opacity = B.wert(t, 0.4, 0.6, 0, 1, 'auftritt');        // Zeit, Start, Dauer, von, nach, Kurve
  titel.style.transform = `translateY(${B.spur([[0.4, 40], [1.0, 0, 'auftritt'], [5.0, 0], [5.4, -30, 'abgang']], t)}px)`;
  punkte.forEach((punkt, i) => {                                       // versetzte Einsätze
    punkt.style.opacity = B.fortschritt(t, B.staffel(1.2, i, 0.06), 0.5, 'auftritt');
  });
};
```

- **Kurven nach Rolle:** `'auftritt'` (bremst weich ab), `'abgang'` (beschleunigt), `'weich'` (Kamerafahrt, Farbwechsel), `'ueberschwung'` (nur Position und Größe), `'linear'`. Außerdem vier Zahlen wie in `cubic-bezier` und Namen wie `'power2.out'`, `'back.out'`, `'expo.inOut'`.
- `B.wert(t, start, dauer, von, nach, kurve)` – eine Bewegung. Vor dem Start gilt `von`, nach dem Ende `nach`.
- `B.spur([[zeit, wert, kurve], …], t)` – mehrere Stationen eines Werts hintereinander. Die Kurve gilt für den Weg zu diesem Punkt.
- `B.fortschritt(t, start, dauer, kurve)` – Anteil 0–1, wenn du selbst weiterrechnest.
- `B.staffel(start, index, abstand)` – Startzeit bei versetzten Einsätzen.
- `B.stoss(t - ereignis, anstieg, abfall)` – kurzer Ausschlag nach einem Ereignis, danach wieder 0.
- `B.feder(t - start)` – Feder von 0 nach 1, nur für Position und Größe.
- `B.stufen(t, 12)` – Zeit in ganzen Schritten für ruckelnde Stile.
- `B.zufall(7)` – Zufallszahlen mit festem Startwert: `const z = B.zufall(7); z();`. Einmal beim Aufbau der Seite ziehen, nicht in `seek`.

Zeiten aus der Sprecherstimme bleiben führend: `B.wert(t, sprechzeit('a3', 'Wort') - 0.1, 0.5, 0, 1, 'auftritt')`.

## Stil

Steht im Auftrag eine Zeile „Stil: <Name> – <Beschreibung>“, hat die Person diesen Stil in der Stil-Auswahl des Studios gewählt.

- Setze ihn im ganzen Video durch: Farben, Linien, Flächen, Texturen, Schrift und die Art der Bewegung passen dazu. Mische keinen zweiten Stil hinein.
- Baue den Stil mit HTML, CSS und SVG nach (zum Beispiel SVG-Filter für Papier, Kreide oder Aquarell, Muster für Rasterpunkte, Verläufe für 3D- und Knet-Look). Lade dafür nichts aus dem Internet.
- Auch die Bewegung gehört zum Stil: Knet- und Papierschnitt-Look ruckeln leicht (zum Beispiel 12 Schritte pro Sekunde über gerundete Zeit), Whiteboard und Strichzeichnung zeichnen sich auf, Pixel Art springt in ganzen Pixeln.
- Lesbarkeit geht vor: Texte bleiben auch im gewählten Stil gut lesbar.
- Nenne den Stil im Ablaufplan, damit die Person ihn bestätigen kann. Markenfarben oder ein Logo aus dem Auftrag bleiben erhalten und werden in den Stil eingepasst.

## Markenprofil

Ein Markenprofil hält die Farben einer Marke mit festen Rollen fest. Es liegt in `assets/marke.json` und gilt dann für jedes Video, solange die Person nichts anderes sagt. Bei den Farben geht es auch einem gewählten Stil vor: Der Stil bestimmt Formen, Linien und Bewegung.

- **Rollen:** `hintergrund` (Grundfläche), `flaeche` (Karten und Kästen), `text` (Schrift und Linien), `akzent` (das eine, was hervorstechen soll), `akzent2` (sparsam). Benutze jede Farbe nur in ihrer Rolle. Der Akzent bleibt selten: höchstens ein Zehntel des Bildes.
- **Benutzen:** `tools/marke.py zeigen` gibt das Profil und fertige CSS-Variablen aus (`--marke-hintergrund` …). Füge sie in die Animation ein und arbeite nur mit ihnen. Abstufungen entstehen durch Aufhellen, Abdunkeln oder Deckkraft derselben Farbe, nicht durch neue Farbtöne.
- **Anlegen:** nur, wenn die Person es möchte. Miss zuerst: `tools/marke.py messen assets/logo.png` nennt die Farben eines Bildes (bei einem SVG-Logo lies die Farben direkt aus der Datei); `tools/marke.py seite <Adresse>` die Farben und Schriften einer Webseite (nur bei eingeschaltetem Internetzugriff). Schlage dann die Rollen vor, lass sie bestätigen und speichere mit `tools/marke.py anlegen --name "…" --hintergrund "#…" --text "#…" --akzent "#…"` (optional `--flaeche`, `--akzent2`, `--schrift-ueberschrift`, `--schrift-text`).
- **Lesbarkeit:** Meldet `anlegen` zu wenig Kontrast, sage es der Person und schlage eine dunklere oder hellere Abstufung vor. Ändere Markenfarben nie stillschweigend.
- **Schriften:** Das Profil nennt nur Namen. Benutze eine Schrift nur, wenn sie auf dem Rechner oder in `assets` liegt; sonst eine ähnliche Systemschrift, und sage das dazu.
- **Prüfung:** `tools/pruefen.py bild` meldet Bilder, in denen größere Flächen andere Farbtöne haben als das Profil. Bei Fotos, gewollten Bildern und Überblendungen zwischen zwei Markenfarben darfst du den Hinweis übergehen.

## Änderungen an einer Szene

Die Person wählt Stellen in der Zeitleiste des Studios aus. Der Auftrag beginnt dann zum Beispiel mit „In der Szene „Szene 2: Die helle Hälfte“ (0:05–0:10) von mond_vorschau.mp4, beim Text „Halbmond“:“.

- Ändere nur diese Szene und nur das Genannte. Alles andere bleibt, wie es ist – auch Zeiten, Farben und Texte der anderen Szenen.
- Die Zeitangabe gilt für das genannte Video. Suche die Stelle in der Animation über den Szenennamen und den genannten Text oder Satz, nicht nur über die Sekunden.
- Ändert sich ein gesprochener Satz, erzeuge die Stimme neu (unveränderte Sätze kommen aus dem Zwischenspeicher) und rendere mit der neuen Zeitleiste.
- Rendere danach die Vorschau unter demselben Namen neu.

## Technik

- Jeder Zeitpunkt entsteht allein aus `t`: keine Echtzeituhr, keine `setTimeout`/`setInterval`, keine CSS-`transition`, kein `Math.random()` ohne festen Seed, keine Abrufe aus dem Internet.
- `seek(t)` setzt den ganzen Zustand neu. Derselbe Zeitpunkt sieht immer gleich aus, egal von wo man kommt.

## Erklärvideos

Ein Erklärvideo ist verständlich, wenn man es **ohne Bild** hört und **ohne Ton** sieht.

- **Aufhänger im ersten Satz:** eine Frage, ein Problem oder eine überraschende Zahl. Keine Begrüßung, keine Ankündigung.
- **Eine Einsicht pro Szene.** Was nicht zur Einsicht gehört, fliegt raus.
- **Zeigen statt aufzählen.** Diagramme bauen sich Stück für Stück auf, während darüber gesprochen wird. Keine Textwände: höchstens sieben Wörter gleichzeitig im Bild, der Rest wird gesprochen.
- **Starker Schluss jeder Szene:** ein Ergebnis oder die Frage, die die nächste Szene beantwortet.
- **Am Ende:** die Kernaussage in einem Satz, dann die Handlungsaufforderung.
- **Fakten** nur aus dem, was die Person liefert oder was sicher stimmt. Unsicheres nachfragen, nichts erfinden. Bei Zahlen die Quelle nennen.
- Länge nach Inhalt: grob 2,3 Wörter pro Sekunde. 60 Sekunden sind etwa 130 Wörter.

## Sprecherstimme und Untertitel

Reihenfolge einhalten – **erst der Ton, dann die Animation**, denn die Bilder richten sich nach der Stimme:

1. Sprechertext als `projekte/<Gespräch>/sprechertext.txt` schreiben:
   ```
   # Szene 1: Aufhänger
   Ein Abschnitt hat ein bis vier kurze Sätze, höchstens 20 Wörter pro Satz.

   Eine Leerzeile beginnt den nächsten Abschnitt. {CMG|C M G} zeigt im Untertitel „CMG“ und spricht „C M G“.
   PAUSE: 600
   ```
   Schreibe fürs Ohr: aktive Verben, keine Klammern, keine Abkürzungen, Zahlen ausgeschrieben, wenn sie sonst falsch gelesen werden.
2. `tools/sprecher.py pruefen projekte/<Gespräch>/sprechertext.txt` – Hinweise beheben.
3. Der Sprechertext gehört in den Ablaufplan. Erst nach der Freigabe weiter.
4. `tools/sprecher.py sprechen projekte/<Gespräch>/sprechertext.txt --out projekte/<Gespräch>/ton`
   Das erzeugt `sprecher.wav`, `zeitleiste.json`, `zeitleiste.js` und `untertitel.srt`. Ohne `--dienst` gilt die Einstellung der Person im Studio. Andere Stimme: `--stimme <Name>` (Liste mit `tools/sprecher.py stimmen`). Sprache der Stimme: Hat die Person im Studio Deutsch oder Englisch gewählt, meldet `pruefen` das – schreibe den Sprechertext dann in dieser Sprache, `--sprache` ist nicht nötig. Ohne diese Einstellung spricht die Stimme Deutsch; ist der Sprechertext nicht deutsch, gib die Sprache an, z. B. `--sprache en-US`. Wünscht die Person im Auftrag ausdrücklich eine andere Sprache, gilt der Auftrag: `--sprache` angeben.
5. Animation nach der Zeitleiste bauen. In der HTML-Datei `<script src="ton/zeitleiste.js"></script>` einbinden, dann:
   - `ZEITLEISTE.dauer` ist das Ende des letzten Worts. Das Video ist eine Sekunde länger (Ausklang); `tools/rendern.py` rechnet das selbst.
   - `sprechzeit('a3')` ist die Sekunde, in der Abschnitt a3 beginnt; `sprechzeit('a3', 'Wort')` die Sekunde eines Worts.
   - Ein Bild erscheint kurz **vor** dem Wort, das es erklärt (etwa 0,1 s).
   - Steht in der Zeitleiste `"wortzeiten": "geschaetzt"` (Google-Stimme), richte Bewegungen nur am Beginn von Abschnitten aus und halte Abschnitte kurz.
   - Schreibe keine festen Sekunden in die Animation. Ändert sich ein Satz, ändern sich die Zeiten.
6. Untertitel aus `ZEITLEISTE` einblenden, wenn die Person Untertitel möchte oder das Video für soziale Medien ist: höchstens zwei Zeilen, unten in der sicheren Zone, gut lesbar auf jedem Hintergrund.
7. Rendern und den Ton unterlegen in einem Aufruf:
   `tools/rendern.py projekte/<Gespräch>/<name>.html --ton projekte/<Gespräch>/ton --out exports/<Gespräch>/<name>_vorschau.mp4`
   Mit Musik zusätzlich `--musik assets/<datei>`; sie wird leise unter die Stimme gelegt. Die Lautstärke wird einheitlich eingestellt. Die Untertiteldatei landet als `<name>_vorschau.srt` neben dem Video.

Ändert die Person einen Satz: Sprechertext ändern, Schritt 4 wiederholen (nur der geänderte Abschnitt wird neu erzeugt), neu rendern.

Meldet `tools/sprecher.py` einen FEHLER (kein Internet, fehlender oder abgelehnter Google-Schlüssel, Tageslimit), gib die Meldung in einfachen Worten weiter und biete an, den anderen Dienst zu verwenden. Bewerte den Klang nicht selbst – bitte die Person, die Vorschau anzuhören.
