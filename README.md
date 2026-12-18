<img src="docs/images/icon.png" alt="" width="72" align="right">

# Claude Motionreel Generator (CMG)

🇬🇧 [English version](README.en.md)

**Dein eigenes Studio für KI-erstellte Motion-Design-Videos, eingerichtet mit einem Doppelklick.**

Du beschreibst Claude in normalen Worten, welches Video du möchtest. Claude baut daraus eine Animation, prüft die Einzelbilder und speichert das fertige Video als MP4-Datei.

Dieses Paket installiert alles, was dafür nötig ist. Technische Vorkenntnisse brauchst du nicht.

<sub>Gefällt dir das Projekt? Ein ⭐ oben rechts auf GitHub oder ein [Kaffee](https://buymeacoffee.com/normanschou) hilft sehr – mehr unter [Projekt unterstützen](#projekt-unterstützen).</sub>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/studio-dunkel.png">
  <img src="docs/images/studio-hell.png" alt="Das Motion Studio: links der Chat mit Claude, rechts das fertige Video und Vorschaubilder" width="100%">
</picture>

<sub>Das Motion Studio im Browser: links der Auftrag und Claudes Arbeitsschritte, rechts das fertige Video.</sub>

---

## Was du brauchst

- Einen Computer mit **Windows 10/11**, **macOS** oder **Linux** (Ubuntu, Debian, Fedora, Arch)
- Eine **Internetverbindung** und etwa **3 GB freien Speicherplatz**
- Ein **Claude-Konto mit Zugang zu Claude Code**, z. B. Claude Pro oder Max, **oder** ein **ChatGPT-Konto mit Codex-Zugang**, z. B. ChatGPT Plus oder Pro
- Etwa **15–30 Minuten**. Der Großteil läuft automatisch.

---

## Installation

### Windows

1. Klicke oben auf dieser Seite auf den grünen Knopf **„Code“** und dann auf **„Download ZIP“**.
2. Öffne deinen Download-Ordner. Klicke mit der rechten Maustaste auf die ZIP-Datei und wähle **„Alle extrahieren“**.
3. Öffne den entpackten Ordner und doppelklicke auf **`Windows-Installation.bat`**.
4. Falls Windows warnt („Der Computer wurde durch Windows geschützt“): Klicke auf **„Weitere Informationen“** und dann auf **„Trotzdem ausführen“**.
5. Fragt Windows zwischendurch „Möchten Sie zulassen, dass …“, klicke auf **„Ja“**.

<details>
<summary>Alternative: Installation mit einer Zeile (für Fortgeschrittene)</summary>

Öffne über das Startmenü **PowerShell**, füge diese Zeile ein und drücke Enter:

```powershell
irm https://raw.githubusercontent.com/normannormalmann/Claude-Motionreel-Generator-CMG/main/install.ps1 -OutFile "$env:TEMP\cmg.ps1"; powershell -ExecutionPolicy Bypass -File "$env:TEMP\cmg.ps1"
```
</details>

### Mac

1. Öffne das Programm **Terminal**. Drücke dazu `⌘ Cmd` + `Leertaste`, tippe `Terminal` und drücke Enter.
2. Kopiere diese Zeile, füge sie im Terminal ein (`⌘ Cmd` + `V`) und drücke Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/normannormalmann/Claude-Motionreel-Generator-CMG/main/install.sh | bash
```

3. Wenn du nach deinem **Passwort** gefragt wirst, gib dein Mac-Passwort ein und drücke Enter. **Beim Tippen erscheinen keine Zeichen.** Das ist normal.
4. Bietet dein Mac an, die „Befehlszeilen-Entwicklerwerkzeuge“ zu installieren, klicke auf **„Installieren“**.
5. Fragt dein Mac, ob „Terminal“ auf den Ordner **Dokumente** zugreifen darf, klicke auf **„Erlauben“**.

<details>
<summary>Alternative: Doppelklick statt Terminal</summary>

Lade wie bei Windows die ZIP-Datei herunter und doppelklicke auf **`Mac-Installation.command`**.
Meldet macOS, dass die Datei nicht geöffnet werden kann: Öffne **Systemeinstellungen → Datenschutz & Sicherheit**, scrolle nach unten und klicke auf **„Dennoch öffnen“**.
</details>

### Linux

Öffne ein Terminal, füge diese Zeile ein und drücke Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/normannormalmann/Claude-Motionreel-Generator-CMG/main/install.sh | bash
```

Wenn du nach deinem Passwort gefragt wirst, gib es ein und drücke Enter. Beim Tippen erscheinen keine Zeichen.

---

## Dein erstes Video

1. Doppelklicke auf **„Motion Studio“** auf deinem Schreibtisch bzw. Desktop. Auf dem Mac findest du es auch im Finder unter **Programme**. Das Studio öffnet sich in deinem Browser.
2. Beim ersten Start klickst du auf **„Jetzt anmelden“** und meldest dich mit deinem Claude-Konto an.
3. Klicke unten auf eine Vorlage, z. B. **„Showreel“**, oder beschreibe dein Video in eigenen Worten. Klicke dann auf **„Senden“**.
4. Claude plant, rendert und prüft das Video. Du siehst links, woran Claude gerade arbeitet. Zuerst entsteht immer nur eine schnelle **Vorschau** in niedriger Auflösung. Sie erscheint rechts und lässt sich direkt abspielen.
5. Für Änderungen schreibst du einfach weiter, z. B. „Mach die zweite Szene langsamer“.
6. Gefällt dir die Vorschau, klickst du rechts auf **„Finale Version erstellen“**. Erst dann wird das Video in voller Auflösung gerendert.

<img src="docs/images/anmeldung.png" alt="Anmeldefenster im Motion Studio" width="640">

<sub>Beim ersten Start meldest du dich direkt im Studio bei Claude an.</sub>

Eigene Musik, Logos oder Bilder ziehst du rechts in das Feld **„Eigene Dateien“**. Mit **„Neues Gespräch“** beginnst du ein neues Projekt. Deine Videos bleiben dabei erhalten.

**Frühere Gespräche:** Über **„Gespräche“** oben findest du alle bisherigen Gespräche. Das Suchfeld durchsucht Titel und alle Nachrichten, auch die Antworten der KI. Mit **„Öffnen“** machst du genau dort weiter, wo du aufgehört hast, mit dem Verlauf und den Videos dieses Gesprächs.

<img src="docs/images/gespraeche.png" alt="Frühere Gespräche durchsuchen und wieder öffnen" width="640">

> **Gut zu wissen:** Damit du nicht bei jedem Schritt etwas bestätigen musst, darf Claude im Studio selbstständig Dateien anlegen und Befehle ausführen, etwa zum Rendern. Das Studio ist nur auf deinem eigenen Computer und nur über das Symbol „Motion Studio“ erreichbar. Claude hat dabei grundsätzlich dieselben Rechte wie du. Gib Claude deshalb nur Dateien und Webseiten zur Verarbeitung, denen du vertraust. Für ChatGPT (Codex) gilt dasselbe: Es läuft im Studio ohne eigene Sicherheits-Sandbox. Websuche und Erweiterungen sind dafür abgeschaltet.

**Wo ist mein Studio-Ordner?**

| System | Ordner |
|---|---|
| Windows | **Dokumente** → `Claude-Motion-Studio` |
| Mac | **Dokumente** → `Claude-Motion-Studio` |
| Linux | **Dokumente** bzw. **Documents** → `Claude-Motion-Studio` |

Darin findest du:

- `exports`: deine Videos, mit einem eigenen Unterordner pro Gespräch. Rechts im Studio siehst du nur die Videos des aktuellen Gesprächs.
- `projekte`: die Quelldateien der Animationen, ebenfalls pro Gespräch
- `assets`: hier legst du eigene Musik, Logos oder Bilder ab
- `BEISPIEL-PROMPTS.md`: weitere Beispiel-Aufträge
- `presets.json`: deine eigenen Vorlagen
- `CLAUDE.md`: die Arbeitsregeln für die KI. Sie gelten für Claude und ChatGPT. Du kannst sie anpassen.

---

## ChatGPT statt Claude verwenden

Oben rechts unter **„Modell“** wählst du, wer dein Video baut:

| Auswahl | Dienst | Anmeldung |
|---|---|---|
| Opus, Sonnet | Claude (Claude Code) | Claude-Konto, z. B. Pro oder Max |
| GPT-6.3-Astra, GPT-6.2-Sol | ChatGPT (über OpenAI Codex) | ChatGPT-Konto, z. B. Plus oder Pro |

<img src="docs/images/modell-auswahl.png" alt="Modellauswahl mit Claude (Opus, Sonnet) und ChatGPT (GPT-6.3-Astra, GPT-6.2-Sol)" width="420">

Wählst du zum ersten Mal ein GPT-Modell, fragt das Studio nach deiner ChatGPT-Anmeldung. Ein API-Schlüssel ist nicht nötig. Die Nutzung läuft über die Grenzen deines ChatGPT-Abos.

<img src="docs/images/anmeldung-chatgpt.png" alt="Anmeldefenster für ChatGPT im Motion Studio" width="640">

Du kannst auch mitten im Gespräch wechseln. Der neue Dienst kennt den bisherigen Verlauf aber nicht. Beschreib ihm kurz, woran ihr gerade arbeitet, oder beginne ein **„Neues Gespräch“**.

---

## Erklärvideos mit Sprecherstimme

Das Studio kann Erklärvideos mit gesprochenem Text und Untertiteln erstellen. Wähle dafür die Vorlage **„Erklärvideo“**, **„Erklärvideo aus Material“** oder **„Schritt-für-Schritt-Anleitung“**.

1. Die KI zeigt dir zuerst einen **Ablaufplan** mit dem vollständigen Sprechertext.
2. Mit **„Plan freigeben“** startest du die Umsetzung. Soll sich etwas ändern, schreibe es einfach ins Eingabefeld.
3. Die KI erzeugt den Sprecherton, richtet die Bilder nach der Stimme aus und legt neben das Video eine Untertitel-Datei (`.srt`).

Welche Stimme spricht, stellst du unter **„Einstellungen“ → „Sprecherstimme“** ein:

| Dienst | Kosten | Hinweis |
|---|---|---|
| **Microsoft** (Standard) | kostenlos | Braucht keine Anmeldung. Nutzt einen inoffiziellen Zugang zu Microsofts Sprachausgabe, der sich ändern oder wegfallen kann. |
| **Google Gemini** | Google berechnet die Nutzung über dein Konto | Braucht einen API-Schlüssel aus [Google AI Studio](https://aistudio.google.com/apikey). Du trägst ihn im Studio ein. |

> **Gut zu wissen:** Der Sprechertext wird zur Sprachausgabe an den gewählten Dienst gesendet. Der Google-Schlüssel bleibt auf deinem Rechner. Die KI im Studio kann ihn verwenden, so wie sie auch sonst mit deinen Rechten arbeitet.

Dort wählst du auch die **Sprache** der Stimme: Deutsch, Englisch oder „Wie der Sprechertext“ (Standard). Unter **„Stimme“** suchst du dir eine bestimmte Stimme aus, und mit **„Probe hören“** spricht sie einen kurzen Satz vor. Bei Google wird auch die Probe über deinen Schlüssel berechnet.

Ändert sich ein Satz, wird nur dieser Abschnitt neu gesprochen.

### Stil wählen

Unter dem Eingabefeld öffnet **„Stil wählen“** eine Übersicht mit 38 Stilen, jeder mit kleinem Vorschaubild: von Flat Design, Bauhaus und Neon über Comic, Manga, Aquarell und Pixel Art bis zu Whiteboard, Blaupause und Infografik. Du kannst suchen und nach Art filtern. Ein Klick schreibt den Stil in deinen Auftrag (z. B. „Stil: Aquarell – weich verlaufende Farbflächen …“); ein anderer Stil ersetzt ihn.

### Vorschlagsbilder und Figuren

Bevor ein neues Video entsteht, zeichnet die KI 4–5 Standbilder vom wichtigsten Moment. Hast du einen Stil gewählt, sind es Varianten in diesem Stil, sonst verschiedene Stile. Die Bilder erscheinen unter ihrer Antwort, jedes mit einem Knopf **„Vorschlag … nehmen“**. Erst nach deiner Wahl baut sie den Film, genau in diesem Look. Gefällt dir ein Bild fast, schreibe einfach, was sich ändern soll. Willst du ohne Vorschläge starten, schreib „ohne Vorschläge“ oder „leg direkt los“ in deinen Auftrag.

Figuren zeichnet die KI nach festen Regeln: erwachsene Proportionen, Hände mit Fingern, Licht und Schatten aus einer Richtung, wechselnde Linienstärke, Details an Haaren und Kleidung. Liegen eigene Figuren oder Illustrationen in `assets`, benutzt sie diese statt neu zu zeichnen. Das ergibt die beste Qualität.

### Internetzugriff

Standardmäßig bekommt die KI keine Werkzeuge für das Internet und ist angewiesen, nichts abzurufen. Unter **„Einstellungen“** kannst du erlauben, dass sie Links öffnet und im Web sucht, zum Beispiel um sich eine Webseite als Vorlage anzusehen. Der Schalter ist keine technische Sperre: Die KI arbeitet mit einer Konsole auf deinem Rechner. Öffne nur Seiten, denen du vertraust: Die KI liest dort fremde Inhalte und arbeitet auf deinem Rechner mit deinen Rechten.

### Marken und Projekte

Arbeitest du für mehrere Firmen oder Kunden, legst du oben unter **„Marke“** mit **„Neue Marke …“** für jede eine eigene Marke an. Jede Marke hat ihren eigenen Ordner im Studio-Ordner:

```
Marken/Cosona/
  Dateien/               Logos, Bilder, Musik und das Markenprofil
  Kapitalanlage-Reel/    die fertigen Videos dieses Projekts
    quellen/             Arbeitsdateien der KI
```

„Eigene Dateien“, die Gesprächsliste und das Markenprofil zeigen immer nur, was zur gewählten Marke gehört. Über dem Eingabefeld gibst du dem **Projekt** einen Namen. Ein vorhandener Name setzt das Projekt fort, ohne Namen vergibt das Studio einen mit Datum. Unter **„Allgemein“** bleibt alles wie bisher in `assets`, `exports` und `projekte`.

### Markenprofil

Damit jedes Video zu deiner Marke passt, kann die KI ein Markenprofil anlegen: wenige Farben mit festen Rollen (Hintergrund, Fläche, Text, Akzent). Bitte sie zum Beispiel: „Lege ein Markenprofil aus meinem Logo in assets an.“ Sie misst die Farben, schlägt die Rollen vor und prüft, ob Text darauf gut lesbar ist. Das Profil liegt als `assets/marke.json` im Studio-Ordner und gilt dann für alle neuen Videos. Bei eingeschaltetem Internetzugriff kann die KI die Farben auch von einer Webseite ablesen.

### 3D

Unter **„Einstellungen“** kannst du erlauben, dass die KI echte 3D-Szenen baut: räumliche Gegenstände, Drehungen, Kamerafahrten. Dafür lädt der Installer die freie Bibliothek [three.js](https://threejs.org) (MIT-Lizenz) in einer geprüften Version. Eine Grafikkarte ist nicht nötig. 3D-Videos brauchen beim Rendern länger: ein Video von 30 Sekunden einige Minuten, in voller Auflösung mehr. Standardmäßig ist 3D aus.

### Fortschritt und Rückmeldung

Während die KI arbeitet, zeigt eine Leiste über dem Eingabefeld, wo sie gerade steht: **Planen → Stimme → Bauen → Prüfen → Rendern**. Beim Rendern siehst du, wie viele Bilder schon fertig sind.

Soll sich an einer bestimmten Stelle etwas ändern, halte das Video dort an und klicke auf **„Hier ändern“**. Das Studio schreibt die Stelle in den Auftrag (z. B. „Bei 0:12 in intro_vorschau.mp4:“), und du ergänzt nur noch, was anders werden soll. Genauso geht es mit einem Klick auf ein Bild der Kontaktübersicht unter dem Video.

Noch genauer geht es mit der **Zeitleiste** unter dem Video: Sie zeigt die Szenen des Videos. Ein Klick auf eine Szene springt dorthin und zeigt, was darin gesprochen wird und welche Texte im Bild stehen. Mit **„Diese Szene ändern“** oder einem Klick auf einen Satz oder Text steht genau diese Stelle im Auftrag (z. B. „In der Szene „Szene 2: Die helle Hälfte“ (0:05–0:10) …, beim Text „Halbmond“:“).

---

## Sprache

Das Studio gibt es auf **Deutsch** und **Englisch**. Es richtet sich nach der Sprache deines Browsers. Umstellen kannst du sie im Studio unter **„Einstellungen“ → „Sprache“**. Die KI antwortet dann ebenfalls in dieser Sprache.

---

## Updates

Das Studio prüft einmal am Tag, ob es eine neue Version gibt. Ist eine da, erscheint oben der Knopf **„Update verfügbar“**. Ein Klick zeigt, was sich ändert, und **„Jetzt aktualisieren“** spielt das Update ein:

- Während ein Auftrag läuft, ist das Update gesperrt. Es geht kein Render-Lauf verloren.
- Das Studio schließt sich kurz, aktualisiert sich im Hintergrund und öffnet sich danach von selbst in einem neuen Tab.
- Videos, eigene Dateien, Vorlagen, Gespräche und deine `CLAUDE.md` bleiben erhalten.
- Klappt das Update nicht, startet das Studio mit der bisherigen Version und zeigt, wo das Protokoll liegt.

Jede neue Version wird vorher automatisch unter Windows, macOS und Linux getestet. Für die Prüfung fragt das Studio nur die Datei `versions.json` von GitHub ab, dabei werden keine Daten über dich oder deine Projekte übertragen. Claude Code aktualisiert sich wie gewohnt selbst.

> **Gut zu wissen:** Systemprogramme wie FFmpeg, Python und Node.js aktualisiert das Studio-Update nicht. Die pflegt dein System, z. B. über winget, Homebrew oder die Paketverwaltung von Linux. Unter Linux braucht der Installer dafür dein Passwort, starte ihn also ab und zu von Hand.

---

## Vorlagen

Unter dem Eingabefeld findest du fertige Vorlagen wie **„Showreel“**, **„Produktfilm“**, **„Erklärvideo“**, **„Daten-Story“** oder **„Instagram-Reel“**. Du kannst auch eigene anlegen:

- **Speichern:** Schreib einen Auftrag und klicke auf **„＋ Als Vorlage speichern“**.
- **Platzhalter:** Begriffe in eckigen Klammern wie `[Produkt]` oder `[Zielgruppe]` fragt das Studio beim Verwenden in einem kleinen Formular ab.
- **Marken-Vorgaben:** Leg Format (z. B. 9:16 für Reels), Länge, Farben, Schriften, Logo und weitere Hinweise fest. Das Studio hängt sie automatisch an jeden Auftrag mit dieser Vorlage an. Vorlagen mit Marken-Vorgaben haben einen orangen Punkt.
- **Verwalten:** Unter **„Vorlagen verwalten“** kannst du Vorlagen bearbeiten, kopieren, löschen und als Datei exportieren oder importieren, z. B. um sie im Team zu teilen.

<img src="docs/images/vorlage-bearbeiten.png" alt="Vorlage mit Platzhaltern und Marken-Vorgaben bearbeiten" width="640">

<img src="docs/images/vorlage-ausfuellen.png" alt="Vorlage verwenden: Platzhalter ausfüllen" width="640">

Eigene Vorlagen liegen als `presets.json` im Studio-Ordner. So sind sie in deiner Datensicherung enthalten.

---

## Was genau installiert wird

| Programm | Wofür |
|---|---|
| **Claude Code** | Die KI, die deine Videos plant und baut |
| **Codex** (optional) | Damit kannst du statt Claude auch ChatGPT verwenden. Wird über Node.js installiert. |
| **Motion Studio** | Die Oberfläche im Browser, über die du mit der KI arbeitest |
| **Python** mit Playwright, Pillow und NumPy | Steuert das Rendern der Einzelbilder |
| **edge-tts** und **google-genai** (Python-Pakete) | Sprecherstimme für Erklärvideos (Microsoft bzw. Google) |
| **Chromium** (über Playwright) | Ein unsichtbarer Browser, der die Animation abfotografiert |
| **FFmpeg** | Setzt die Einzelbilder zu einer MP4-Datei zusammen |
| **three.js** | Bibliothek für 3D-Szenen (nur genutzt, wenn du 3D einschaltest) |
| **Node.js** | Hilfswerkzeug für Claude (optional) |
| **Git** (nur Windows) | Wird von Claude Code unter Windows benötigt |
| **Homebrew** (nur Mac) | Paketverwaltung, über die Python und FFmpeg installiert werden |

Die Python-Umgebung liegt bewusst nicht im Ordner Dokumente, sondern im versteckten Programmdaten-Ordner. So bremst sie OneDrive oder iCloud nicht aus.

Bereits installierte Programme werden erkannt und nicht doppelt installiert. Du kannst die Installation gefahrlos erneut starten. Deine eigene `CLAUDE.md` wird dabei nicht überschrieben.

Am Ende rendert der Installer automatisch eine kurze Testanimation. So ist sichergestellt, dass alles funktioniert.

---

## Häufige Probleme

| Problem | Lösung |
|---|---|
| Die Installation bricht mit „FEHLER“ ab | Starte sie einfach noch einmal. Hilft das nicht, schicke die Datei `cmg-install.log` aus deinem Temp-Ordner an den Support. Den Pfad zeigt die Fehlermeldung an. |
| Das Studio öffnet sich nicht | Warte ein paar Sekunden und doppelklicke erneut auf „Motion Studio“. Ein Neustart des Computers hilft ebenfalls. |
| „Verbindung zum Studio unterbrochen“ | Das Studio beendet sich einige Minuten, nachdem du den Browser-Tab geschlossen hast. Starte es einfach wieder über „Motion Studio“. |
| Windows: „winget ist nicht verfügbar“ | Installiere im Microsoft Store die App **„App-Installer“** und starte die Installation erneut. |
| Windows: Python wird nicht gefunden | Installiere Python 3.13 von [python.org](https://www.python.org/downloads/), setze dabei den Haken bei **„Add python.exe to PATH“** und starte die Installation erneut. |
| Das Video zeigt leere oder falsche Bilder | Bitte Claude, `window.seek()`, das Laden der Bilder und Schriften und den Aufnahmezeitpunkt zu prüfen. |
| Das Video wirkt hektisch | Bitte Claude um weniger Szenen, längere Standzeiten und ruhigere Übergänge. |
| Fedora: Der Selbsttest meldet fehlendes H.264 | Aktiviere [RPM Fusion](https://rpmfusion.org/Configuration) und installiere `ffmpeg` daraus. |
| „Codex wurde nicht gefunden“ | Starte den Installer erneut, er richtet Codex mit ein. Codex braucht Node.js. |
| ChatGPT meldet ein erreichtes Nutzungslimit | Dein ChatGPT-Abo hat sein Kontingent für Codex aufgebraucht. Warte, bis es sich erneuert, oder wechsle oben zu Claude. |

---

## Für Fortgeschrittene

- **Anderer Studio-Ordner:** Setze vor der Installation die Umgebungsvariable `CMG_STUDIO_DIR`.
- **Ohne Rückfragen installieren:** `CMG_NONINTERACTIVE=1`
- **Update-Prüfung abschalten:** Umgebungsvariable `CMG_NO_UPDATE_CHECK=1` setzen.
- **Geprüfte Versionen:** `versions.json` legt die Version des Studios sowie die getesteten Versionen von Codex, Playwright, Pillow, NumPy, edge-tts und google-genai fest. Ein wöchentlicher GitHub-Workflow (**Versions-Check**) sucht neue Versionen, testet sie mit dem Installer und schlägt sie dann als Pull Request vor. Damit er PRs anlegen darf, muss unter **Settings → Actions → General** „Allow GitHub Actions to create and approve pull requests“ aktiviert sein, sonst legt er stattdessen ein Issue an. Wer am Studio etwas ändert, erhöht `cmg` in `versions.json`. Erst dann bieten die installierten Studios das Update an.
- **Claude Code direkt in der Konsole:** `studio-im-terminal.ps1` (Windows) oder `studio-im-terminal.sh` (Mac/Linux) im Studio-Ordner.
- **Protokoll der Studio-App:** `studio-app.log` im Programmdaten-Ordner (`%LOCALAPPDATA%\Claude-Motion-Studio` bzw. `~/.local/share/claude-motion-studio`).
- Jede Änderung wird automatisch unter Windows, macOS und Ubuntu getestet. Den Stand siehst du unter **Actions**.

---

## Projekt unterstützen

Ich entwickle das Studio in meiner Freizeit und stelle es kostenlos zur Verfügung. Wenn es dir Arbeit abnimmt, freue ich mich über Unterstützung:

- **Stern auf GitHub:** Klicke oben rechts auf dieser Seite auf **⭐ Star**. Das kostet nichts, dauert eine Sekunde und hilft anderen, das Projekt zu finden.
- **Kaffee spendieren:** Über [Buy Me a Coffee](https://buymeacoffee.com/normanschou) kannst du mir einen Kaffee ausgeben. Jeder Kaffee hält das Projekt am Laufen.

Beide Links findest du auch im Studio unter **„Info“**. Nach deinem ersten fertigen Video erinnert dich das Studio einmalig daran – danach nie wieder.

<a href="https://buymeacoffee.com/normanschou"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="44"></a>

---

## Kontakt

Entwickelt von **Norman Schönherr**. Fragen, Ideen oder Feedback? Melde dich gern.

- Webseite: [normanschoenherr.de](https://normanschoenherr.de)
- E-Mail: [hey@normanschoenherr.de](mailto:hey@normanschoenherr.de)
- Instagram: [@normanschonherr](https://www.instagram.com/normanschonherr/)

Die Kontaktdaten findest du auch im Studio über den Knopf **„Info“**.

---

## Haftungsausschluss

Die Nutzung dieses Projekts erfolgt auf eigene Gefahr. Die Software wird ohne Gewährleistung bereitgestellt, wie sie ist (siehe [Lizenz](LICENSE)).

- **Programme anderer Anbieter:** Der Installer lädt und installiert Programme anderer Anbieter, unter anderem Claude Code, Python, Playwright mit Chromium, FFmpeg, Node.js, Git und Homebrew. Für diese gelten deren eigene Lizenzen und Nutzungsbedingungen. Für ihre Funktion, Sicherheit und Verfügbarkeit übernehme ich keine Verantwortung.
- **Selbstständig arbeitende KI:** Claude legt im Studio selbstständig Dateien an, ändert sie und führt Befehle auf deinem Computer aus. KI-Ergebnisse können fehlerhaft oder unerwartet sein. Sichere wichtige Daten regelmäßig und gib Claude nur Dateien und Webseiten, denen du vertraust.
- **Kosten und Konto:** Für Claude brauchst du ein eigenes Konto mit passendem Abo oder eine API-Abrechnung. Dabei entstehende Kosten und Nutzungslimits liegen bei dir.
- **Datenübertragung:** Deine Aufträge und die Inhalte, die die KI dafür liest, werden zur Verarbeitung an Anthropic übertragen, bei Auswahl eines GPT-Modells an OpenAI. Es gelten die Datenschutz- und Nutzungsbedingungen des jeweiligen Anbieters. Verarbeite keine vertraulichen oder personenbezogenen Daten Dritter ohne Berechtigung.
- **Rechte an Inhalten:** Du bist selbst dafür verantwortlich, dass du die Rechte an verwendeten Inhalten hast, etwa an Musik, Logos, Bildern und Schriften. Das gilt auch für die Nutzung der erzeugten Videos.
- **Keine Verbindung zu Anthropic oder OpenAI:** Claude und Claude Code sind Marken bzw. Produkte von Anthropic, ChatGPT und Codex von OpenAI. Dieses Projekt ist unabhängig und wird von keinem der beiden Unternehmen unterstützt oder geprüft.

Soweit gesetzlich zulässig, ist eine Haftung für Schäden aus der Nutzung ausgeschlossen. Davon unberührt bleibt die Haftung für Vorsatz und grobe Fahrlässigkeit, für Schäden aus der Verletzung von Leben, Körper oder Gesundheit sowie nach zwingenden gesetzlichen Vorschriften wie dem Produkthaftungsgesetz.

---

## Lizenz

[MIT](LICENSE) © 2026 Norman Schönherr
