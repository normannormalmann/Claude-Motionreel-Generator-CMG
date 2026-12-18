/* Sprachen der Oberfläche. Deutsch ist der Ausgangstext; EN ordnet jedem deutschen Text die englische Fassung zu.
   Platzhalter heißen {0}, {1} … Auch Meldungen des Servers (der immer deutsch antwortet) laufen hierüber. */
(() => {
  'use strict';

  const STORAGE_KEY = 'studio-lang';
  const LANGUAGES = ['de', 'en'];
  const MAX_NESTING = 3;

  const EN = {
    // Kopfzeile und Gespräch
    'Update verfügbar': 'Update available',
    'Modell': 'Model',
    'Opus – beste Qualität': 'Opus – best quality',
    'Sonnet – schneller': 'Sonnet – faster',
    'GPT-6.3-Astra – beste Qualität': 'GPT-6.3-Astra – best quality',
    'GPT-6.2-Sol – schneller': 'GPT-6.2-Sol – faster',
    'Gespräche': 'Conversations',
    'Ordner öffnen': 'Open folder',
    'Neues Gespräch': 'New conversation',
    'Gespräch mit Claude': 'Conversation with Claude',
    'Was möchtest du heute erstellen?': 'What would you like to create today?',
    'Beschreibe dein Video in eigenen Worten oder wähle unten eine Vorlage. Die KI plant, rendert und prüft das Video. Fertige Videos erscheinen rechts. Oben unter „Modell“ wählst du zwischen Claude und ChatGPT.':
      'Describe your video in your own words or pick a template below. The AI plans, renders and checks the video. Finished videos appear on the right. Use “Model” at the top to choose between Claude and ChatGPT.',
    'Die KI arbeitet …': 'The AI is working …',
    'Abbrechen': 'Cancel',
    'Vorlagen': 'Templates',
    'Zum Beispiel: Erstelle ein 10-Sekunden-Intro für mein Café „Bohne & Blatt“ in warmen Farben …':
      'For example: Create a 10-second intro for my café “Bean & Leaf” in warm colours …',
    'Strg/⌘ + Enter zum Senden': 'Ctrl/⌘ + Enter to send',
    'Senden': 'Send',
    'Videos dieses Gesprächs': 'Videos in this conversation',
    'Ordner dieses Gesprächs öffnen': 'Open this conversation’s folder',
    'Ordner': 'Folder',
    'Noch keine Videos in diesem Gespräch. Starte links mit einem Auftrag.':
      'No videos in this conversation yet. Start with a request on the left.',
    'Eigene Dateien': 'Your files',
    'Musik, Logos oder Bilder': 'Music, logos or images',
    'hierher ziehen oder klicken': 'drag here or click',
    '{0} arbeitet … {1}': '{0} is working … {1}',
    '✓ Fertig': '✓ Done',
    'Vorschau': 'Preview',
    'Final': 'Final',
    'Finale Version erstellen': 'Create final version',
    'Rendert dieses Video in voller Auflösung': 'Renders this video in full resolution',
    'Bitte erstelle jetzt die finale Version von {0} in voller Auflösung.':
      'Please create the final version of {0} in full resolution now.',
    'Neues Video: {0}': 'New video: {0}',
    'Vorschaubilder': 'Preview images',
    'Hochgeladen: {0} – du kannst die KI bitten, assets/{0} zu verwenden.':
      'Uploaded: {0} – you can ask the AI to use assets/{0}.',
    'Es läuft gerade noch ein Auftrag.': 'A request is still running.',
    'Neues Gespräch beginnen? Deine Videos und Dateien bleiben erhalten.':
      'Start a new conversation? Your videos and files will be kept.',
    'Verbindung zum Studio unterbrochen. Bitte „Motion Studio“ neu starten.':
      'Lost connection to the studio. Please restart “Motion Studio”.',
    'Bitte öffne das Studio erneut über das Symbol „Motion Studio“.':
      'Please open the studio again using the “Motion Studio” icon.',
    'Unbekannter Fehler': 'Unknown error',
    'Sprecherstimme': 'Narrator voice',
    'Für Erklärvideos mit gesprochenem Text. Der Sprechertext wird dafür an den gewählten Dienst gesendet.':
      'For explainer videos with narration. The narration text is sent to the selected service.',
    'Dienst': 'Service',
    'Microsoft (kostenlos)': 'Microsoft (free)',
    'Google Gemini (eigener Schlüssel)': 'Google Gemini (your own key)',
    'Google-API-Schlüssel': 'Google API key',
    'Schlüssel entfernen': 'Remove key',
    'Ein Google-Schlüssel ist hinterlegt.': 'A Google key is stored.',
    'Der Google-Schlüssel kommt aus den Einstellungen deines Computers (GEMINI_API_KEY).':
      'The Google key comes from your computer’s settings (GEMINI_API_KEY).',
    'Sprecherstimme gespeichert.': 'Narrator voice saved.',
    'Sprache der Sprecherstimme gespeichert.': 'Narrator language saved.',
    'Wie der Sprechertext': 'Same as the narration text',
    'Englisch': 'English',
    'Unbekannte Sprache für die Sprecherstimme.': 'Unknown language for the narrator voice.',
    'Bitte den Google-Schlüssel einfügen.': 'Please paste the Google key.',
    'Google-Schlüssel gespeichert.': 'Google key saved.',
    'Google-Schlüssel entfernt. Die Sprecherstimme kommt jetzt von Microsoft.':
      'Google key removed. The narrator voice now comes from Microsoft.',
    'Das sieht nicht nach einem Google-Schlüssel aus. Bitte den Schlüssel vollständig und ohne Leerzeichen einfügen.':
      'That does not look like a Google key. Please paste the complete key without spaces.',
    'Unbekannter Dienst für die Sprecherstimme.': 'Unknown service for the narrator voice.',
    'Die Einstellung ließ sich nicht speichern. Bitte erneut versuchen.': 'The setting could not be saved. Please try again.',
    'Für die Google-Stimme wird ein API-Schlüssel gebraucht. Bitte zuerst den Schlüssel eintragen.':
      'The Google voice needs an API key. Please enter the key first.',
    'Plan freigeben': 'Approve plan',
    'Der Ablaufplan passt. Bitte setze ihn jetzt um und erstelle die Vorschau.':
      'The plan looks good. Please build it now and create the preview.',
    'Oder schreibe unten, was sich ändern soll.': 'Or write below what should change.',
    'Vorschlag {0}': 'Option {0}',
    'Marke': 'Brand',
    'Allgemein': 'General',
    'Neue Marke …': 'New brand …',
    'Name der neuen Marke (z. B. Firma oder Kunde):': 'Name of the new brand (e.g. company or client):',
    'Jede Marke hat eigene Dateien, Projekte und Gespräche': 'Each brand has its own files, projects and conversations',
    'Projekt': 'Project',
    'Projekt: {0}': 'Project: {0}',
    'Name, z. B. Kapitalanlage-Reel (optional)': 'Name, e.g. Investment-Reel (optional)',
    'Alles aus diesem Gespräch landet im Ordner dieses Projekts. Ein vorhandener Name setzt das Projekt fort.': 'Everything from this conversation goes into this project’s folder. An existing name continues that project.',
    'Diese Marke gibt es nicht.': 'This brand does not exist.',
    'Der Name eignet sich nicht. Erlaubt sind Buchstaben, Ziffern, Leerzeichen und Bindestriche, höchstens 40 Zeichen.': 'This name cannot be used. Letters, digits, spaces and hyphens are allowed, at most 40 characters.',
    'Der Projektname eignet sich nicht als Ordner. Erlaubt sind Buchstaben, Ziffern, Leerzeichen und Bindestriche, höchstens 40 Zeichen.': 'This project name cannot be used as a folder. Letters, digits, spaces and hyphens are allowed, at most 40 characters.',
    'Vorschlag {0} nehmen': 'Choose option {0}',
    'Groß ansehen': 'View large',
    'Die Bilder erscheinen gleich …': 'The pictures will appear in a moment …',
    'Keine Vorschlagsbilder gefunden. Schreibe unten, wie es weitergehen soll.': 'No proposal pictures found. Write below how to continue.',
    'Oder schreibe unten, was du an einem Vorschlag ändern möchtest.': 'Or write below what you would like to change in an option.',
    'Ich nehme Vorschlag {0}. Bitte baue das Video in diesem Look.': 'I choose option {0}. Please build the video in this look.',
    'Die Sprache lässt sich nicht umstellen, weil der Browser keine Einstellungen speichert.':
      'The language cannot be changed because the browser does not store settings.',

    // Unterstützen
    'Dein Video ist fertig! Gefällt dir das Studio? Ein Stern auf GitHub hilft anderen, es zu finden – und über einen Kaffee freue ich mich sehr.':
      'Your video is ready! Enjoying the studio? A star on GitHub helps others find it – and I’d love a coffee.',
    'Gefällt dir das Studio? Ich entwickle es in meiner Freizeit – über einen Stern oder einen Kaffee freue ich mich sehr.':
      'Enjoying the studio? I build it in my spare time – a star or a coffee would mean a lot.',
    '⭐ Stern auf GitHub geben': '⭐ Star on GitHub',
    '☕ Kaffee spendieren': '☕ Buy me a coffee',
    'Schließen': 'Close',

    // Anmeldung
    'Bei Claude anmelden': 'Sign in to Claude',
    'Bei ChatGPT anmelden': 'Sign in to ChatGPT',
    'Damit Claude für dich arbeiten kann, melde dich einmalig mit deinem Claude-Konto an. Dein Browser öffnet sich dafür.':
      'For Claude to work for you, sign in once with your Claude account. Your browser will open for this.',
    'Damit ChatGPT (über Codex) für dich arbeiten kann, melde dich einmalig mit deinem ChatGPT-Konto an, z. B. Plus oder Pro. Dein Browser öffnet sich dafür.':
      'For ChatGPT (via Codex) to work for you, sign in once with your ChatGPT account, e.g. Plus or Pro. Your browser will open for this.',
    'Claude Code wurde nicht gefunden. Bitte den Installer erneut starten.':
      'Claude Code was not found. Please run the installer again.',
    'Codex wurde nicht gefunden. Bitte den Installer erneut starten, er richtet Codex mit ein.':
      'Codex was not found. Please run the installer again; it sets up Codex as well.',
    'Anmeldeseite öffnen': 'Open sign-in page',
    'Code aus dem Browser einfügen:': 'Paste the code from your browser:',
    'Bestätigen': 'Confirm',
    'Jetzt anmelden': 'Sign in now',
    'Ich bin angemeldet': 'I’m signed in',
    'Die Anmeldung hat nicht geklappt. Bitte erneut versuchen.': 'Sign-in didn’t work. Please try again.',
    'Warte auf die Anmeldung im Browser …': 'Waiting for sign-in in your browser …',
    'Angemeldet – los geht’s!': 'Signed in – let’s go!',
    'Anmeldung wird gestartet …': 'Starting sign-in …',
    'Noch nicht angemeldet.': 'Not signed in yet.',

    // Info
    'Entwickelt von Norman Schönherr. Fragen, Ideen oder Feedback? Melde dich gern.':
      'Made by Norman Schönherr. Questions, ideas or feedback? Get in touch.',
    'Webseite': 'Website',
    'E-Mail': 'Email',
    'Sprache': 'Language',
    'Version {0}': 'Version {0}',
    'Claude und Claude Code sind Produkte von Anthropic, ChatGPT und Codex sind Produkte von OpenAI. CMG ist ein unabhängiges Projekt und steht mit keinem der beiden Unternehmen in Verbindung.':
      'Claude and Claude Code are products of Anthropic; ChatGPT and Codex are products of OpenAI. CMG is an independent project and is not affiliated with either company.',

    // Gespräche
    'Durchsuchen, z. B. „Studio Nord“ oder „Logo“': 'Search, e.g. “Studio North” or “logo”',
    'Gespräche durchsuchen': 'Search conversations',
    '1 Auftrag': '1 request',
    '{0} Aufträge': '{0} requests',
    'aktuelles Gespräch': 'current conversation',
    'Öffnen': 'Open',
    'Keine passenden Gespräche gefunden.': 'No matching conversations found.',
    'Noch keine Gespräche.': 'No conversations yet.',
    'Gespräch ohne Auftrag': 'Conversation without a request',

    // Updates
    'Während des Updates schließt sich das Studio kurz und öffnet sich danach von selbst in einem neuen Tab. Deine Videos, Dateien, Vorlagen und Gespräche bleiben erhalten.':
      'During the update the studio closes briefly and then reopens by itself in a new tab. Your videos, files, templates and conversations are kept.',
    'Jetzt aktualisieren': 'Update now',
    'Später': 'Later',
    'Version {0} ist verfügbar. Installiert ist {1}.': 'Version {0} is available. Installed: {1}.',
    'eine ältere Version': 'an older version',
    ' neu: {0}': ' new: {0}',
    'Warte, bis der laufende Auftrag fertig ist.': 'Wait until the current request has finished.',
    'Update hat nicht geklappt': 'Update failed',
    'Beim Update ist ein Fehler aufgetreten.': 'An error occurred during the update.',
    '{0} Das Studio läuft mit der bisherigen Version weiter. Du kannst es später erneut versuchen.':
      '{0} The studio keeps running with the previous version. You can try again later.',
    'Protokoll: {0}': 'Log: {0}',
    'Update installiert – du nutzt jetzt Version {0}.': 'Update installed – you’re now using version {0}.',
    'Das Studio wird aktualisiert … Das kann einige Minuten dauern. Danach öffnet es sich in einem neuen Tab, und du kannst diesen hier schließen.':
      'The studio is updating … This can take a few minutes. It then opens in a new tab, and you can close this one.',
    'Das Studio hat sich nicht wieder gemeldet. Starte es bitte über das Symbol „Motion Studio“. Es zeigt dann, ob das Update geklappt hat.':
      'The studio hasn’t come back. Please start it using the “Motion Studio” icon. It will then show whether the update worked.',

    // Vorlagen
    'Vorlage': 'Template',
    'Vorlage „{0}“': 'Template “{0}”',
    'Fülle die Felder aus. Leere Felder bleiben als Platzhalter im Auftrag stehen.':
      'Fill in the fields. Empty fields stay in the request as placeholders.',
    'In den Auftrag übernehmen': 'Insert into request',
    'Neue Vorlage': 'New template',
    'Importieren': 'Import',
    'Exportieren': 'Export',
    'Name': 'Name',
    'Auftrag': 'Request',
    'Marken-Vorgaben (optional)': 'Brand guidelines (optional)',
    'Marken-Vorgaben': 'Brand guidelines',
    'Mit Marken-Vorgaben': 'With brand guidelines',
    'mit Marken-Vorgaben': 'with brand guidelines',
    'Format': 'Format',
    'beliebig': 'any',
    '16:9 Querformat': '16:9 landscape',
    '9:16 Hochformat (Reels, Stories)': '9:16 portrait (Reels, Stories)',
    '1:1 Quadrat': '1:1 square',
    '4:5 Hochformat (Feed)': '4:5 portrait (feed)',
    'Länge in Sekunden': 'Length in seconds',
    'Farben': 'Colours',
    '＋ Farbe': '＋ Colour',
    'Farbe': 'Colour',
    'Farbe entfernen': 'Remove colour',
    'Schriften': 'Fonts',
    'z. B. Inter für Text, Playfair Display für Titel': 'e.g. Inter for text, Playfair Display for titles',
    'Logo (aus „Eigene Dateien“)': 'Logo (from “Your files”)',
    'kein Logo': 'no logo',
    'Weitere Hinweise': 'Additional notes',
    'z. B. Tonalität, Dinge, die nie vorkommen sollen': 'e.g. tone of voice, things that must never appear',
    'Speichern': 'Save',
    '＋ Als Vorlage speichern': '＋ Save as template',
    'Vorlagen verwalten': 'Manage templates',
    'eingebaut': 'built-in',
    'eigene Vorlage': 'your template',
    '{0} Platzhalter': '{0} placeholder(s)',
    'Verwenden': 'Use',
    'Kopieren': 'Copy',
    'Bearbeiten': 'Edit',
    'Löschen': 'Delete',
    'Vorlage bearbeiten': 'Edit template',
    '{0} (Kopie)': '{0} (copy)',
    'Wird beim Verwenden abgefragt: {0}': 'Asked for when used: {0}',
    'Keine Platzhalter erkannt.': 'No placeholders found.',
    'Ungespeicherte Änderungen verwerfen?': 'Discard unsaved changes?',
    'Vorlage gespeichert.': 'Template saved.',
    'Vorlage „{0}“ wirklich löschen?': 'Really delete template “{0}”?',
    'Vorlage gelöscht.': 'Template deleted.',
    '{0} Vorlage(n) importiert{1}.': '{0} template(s) imported{1}.',
    ', {0} übersprungen': ', {0} skipped',
    'Format: {0}': 'Format: {0}',
    'Länge: {0} Sekunden': 'Length: {0} seconds',
    'Farben: {0} – verwende genau diese Farben': 'Colours: {0} – use exactly these colours',
    'Schriften: {0}': 'Fonts: {0}',
    'Logo: {0} – binde es gut sichtbar ein': 'Logo: {0} – place it clearly visible',
    'Weitere Hinweise: {0}': 'Additional notes: {0}',
    'Vorgaben aus der Vorlage „{0}“ (haben Vorrang vor Standardwerten):':
      'Guidelines from the template “{0}” (take priority over defaults):',
    '16:9 Querformat (1920 × 1080 Pixel)': '16:9 landscape (1920 × 1080 pixels)',
    '9:16 Hochformat (1080 × 1920 Pixel)': '9:16 portrait (1080 × 1920 pixels)',
    '1:1 Quadrat (1080 × 1080 Pixel)': '1:1 square (1080 × 1080 pixels)',
    '4:5 Hochformat (1080 × 1350 Pixel)': '4:5 portrait (1080 × 1350 pixels)',

    // Meldungen des Servers
    'Zugriff verweigert': 'Access denied',
    'Nicht gefunden': 'Not found',
    'Datei nicht gefunden': 'File not found',
    'Unbekannter Dienst.': 'Unknown service.',
    'Es läuft gerade noch ein Auftrag. Bitte warten oder abbrechen.': 'A request is still running. Please wait or cancel it.',
    'Es gibt gerade kein Update.': 'There is no update right now.',
    '{0} wurde nicht gefunden. Bitte den Installer erneut starten.': '{0} was not found. Please run the installer again.',
    'Dieses Gespräch gibt es nicht mehr.': 'This conversation no longer exists.',
    'Bitte einen Auftrag eingeben.': 'Please enter a request.',
    'Das Studio wird gerade aktualisiert.': 'The studio is being updated.',
    'Die Datei ist leer oder zu groß.': 'The file is empty or too large.',
    'Die Datei ist keine gültige Vorlagen-Datei.': 'The file is not a valid template file.',
    'Das Update läuft bereits.': 'The update is already running.',
    'Dieser Dateityp wird nicht unterstützt.': 'This file type is not supported.',
    'Die Datei ist zu groß (max. 500 MB).': 'The file is too large (max. 500 MB).',
    'Der Upload wurde unterbrochen. Bitte erneut versuchen.': 'The upload was interrupted. Please try again.',
    'Ab hier arbeitet {0}. {1} kennt den bisherigen Verlauf dieses Gesprächs nicht.':
      'From here on, {0} is working. {1} doesn’t know the earlier part of this conversation.',
    'Neue Videos dieses Gesprächs landen ab jetzt im Ordner exports/{0}.':
      'New videos from this conversation are now saved in the folder exports/{0}.',
    '{0} konnte nicht gestartet werden: {1}': '{0} could not be started: {1}',
    'Auftrag abgebrochen.': 'Request cancelled.',
    '{0} hat den Auftrag mit einem Fehler beendet.': '{0} finished the request with an error.',
    '{0} muss ein Text sein.': '{0} must be text.',
    '{0} darf keine Zeilenumbrüche oder Steuerzeichen enthalten.': '{0} must not contain line breaks or control characters.',
    'Bitte {0} angeben.': 'Please enter {0}.',
    '{0} ist zu lang (höchstens {1} Zeichen).': '{0} is too long (at most {1} characters).',
    'einen Namen': 'a name',
    'einen Auftragstext': 'a request text',
    'Höchstens {0} Farben sind möglich.': 'At most {0} colours are possible.',
    'Ungültige Farbe: {0}': 'Invalid colour: {0}',
    'Unbekanntes Format: {0}': 'Unknown format: {0}',
    'Die Länge muss eine Zahl in Sekunden sein.': 'The length must be a number of seconds.',
    'Die Länge darf höchstens {0} Sekunden betragen.': 'The length may be at most {0} seconds.',
    'Das Logo muss eine Bilddatei im Ordner assets sein.': 'The logo must be an image file in the assets folder.',
    'Ungültige Vorlage.': 'Invalid template.',
    'Die Vorlagen konnten gerade nicht gelesen werden. Bitte gleich noch einmal versuchen.':
      'The templates couldn’t be read just now. Please try again in a moment.',
    'Die Vorlagen-Datei ist beschädigt und konnte nicht gesichert werden.':
      'The template file is damaged and could not be backed up.',
    'Eingebaute Vorlagen können nicht geändert werden. Lege eine Kopie an.':
      'Built-in templates can’t be changed. Make a copy instead.',
    'Es sind höchstens {0} eigene Vorlagen möglich.': 'At most {0} of your own templates are possible.',
    'Diese Vorlage gibt es nicht (mehr).': 'This template doesn’t exist (any more).',
    'Die Datei enthält keine Vorlagen.': 'The file contains no templates.',
    'Die Datei enthält keine gültigen Vorlagen.': 'The file contains no valid templates.',
    'Das Update wurde unterbrochen.': 'The update was interrupted.',
    'Der Installer hat mit einem Fehler aufgehört.': 'The installer stopped with an error.',
    'Das Update hat zu lange gedauert und wurde abgebrochen.': 'The update took too long and was cancelled.',
    'Das Update konnte nicht ausgeführt werden ({0}).': 'The update could not be run ({0}).',

    // Arbeitsschritte der KI
    'Erstellt {0}': 'Creates {0}',
    'Bearbeitet {0}': 'Edits {0}',
    'Löscht {0}': 'Deletes {0}',
    'Liest {0}': 'Reads {0}',
    'Prüft Bild {0}': 'Checks image {0}',
    'Führt aus: {0}': 'Runs: {0}',
    'Sucht im Web: {0}': 'Searches the web: {0}',
    'Arbeitsschritt: {0}': 'Step: {0}',
    '{0} (+{1} weitere)': '{0} (+{1} more)',
    'Sucht im Projekt': 'Searches the project',
    'Plant die Arbeitsschritte': 'Plans the steps',
    'Prüft den Sprechertext': 'Checks the narration text',
    'Erzeugt die Sprecherstimme': 'Creates the narrator voice',
    'Sucht eine passende Stimme': 'Looks for a suitable voice',
    'Unterlegt den Ton': 'Adds the sound',
    'Prüft den Quelltext der Animation': 'Checks the code of the animation',
    'Prüft die Bilder der Animation': 'Checks the frames of the animation',
    'Prüft das fertige Video': 'Checks the finished video',
    'Rendert das Video': 'Renders the video',
    // Fortschritt
    'Fortschritt': 'Progress',
    'Planen': 'Plan',
    'Stimme': 'Voice',
    'Bauen': 'Build',
    'Prüfen': 'Check',
    'Rendern': 'Render',
    'Fortschritt beim Rendern': 'Rendering progress',
    '{0} von {1} Bildern': '{0} of {1} frames',
    'Alle Bilder fertig – das Video wird zusammengesetzt …': 'All frames done – putting the video together …',
    // Rückmeldung am Video
    'Hier ändern': 'Change here',
    'Übernimmt die aktuelle Stelle des Videos in den Auftrag': 'Adds the current moment of the video to your request',
    'Bei {0} in {1}: ': 'At {0} in {1}: ',
    'Kontaktübersicht von {0}': 'Contact sheet of {0}',
    'Klicke auf ein Bild, um diese Stelle anzusprechen.': 'Click a frame to refer to that moment.',
    'Das Video lädt noch. Bitte gleich noch einmal klicken.': 'The video is still loading. Please click again in a moment.',
    // Zeitleiste mit Szenen
    'Szenen – klicke eine an, um sie zu ändern': 'Scenes – click one to change it',
    'Szenen von {0}': 'Scenes of {0}',
    'Diese Szene ändern': 'Change this scene',
    'Übernimmt die Szene in den Auftrag': 'Adds the scene to your request',
    'Übernimmt genau diese Stelle in den Auftrag': 'Adds exactly this spot to your request',
    'Gesprochen': 'Spoken',
    'Texte im Bild': 'Texts on screen',
    'Klicke auf einen Satz oder Text, um genau ihn anzusprechen.': 'Click a sentence or text to refer to exactly that.',
    '„{0}“ ({1}–{2})': '"{0}" ({1}–{2})',
    'In der Szene {0} von {1}: ': 'In the scene {0} of {1}: ',
    'In der Szene {0} von {1}, beim Satz „{2}“: ': 'In the scene {0} of {1}, at the sentence "{2}": ',
    'In der Szene {0} von {1}, beim Text „{2}“: ': 'In the scene {0} of {1}, at the text "{2}": ',
    // Stil-Auswahl
    'Stil wählen': 'Choose a style',
    'Zeigt Stile mit Vorschaubild zur Auswahl': 'Shows styles with a preview image to choose from',
    'Ein Klick übernimmt den Stil in deinen Auftrag. Die Bilder zeigen die Richtung; dein Video bekommt eigene Inhalte.':
      'One click adds the style to your request. The pictures show the direction; your video gets its own content.',
    'Stil suchen …': 'Search styles …',
    'Stil suchen': 'Search styles',
    'Art des Stils': 'Kind of style',
    'Kein Stil passt zu dieser Suche.': 'No style matches this search.',
    'Stil aus dem Auftrag entfernen': 'Remove the style from the request',
    'Stil: {0} – {1}': 'Style: {0} – {1}',
    'Stil übernommen: {0}': 'Style added: {0}',
    // Einstellungen
    'Internet': 'Internet',
    'Die KI darf Links öffnen und im Web suchen': 'The AI may open links and search the web',
    'Zum Beispiel, um eine Webseite als Vorlage für Farben, Texte oder Stil anzusehen. Gilt ab dem nächsten Auftrag. Öffne nur Seiten, denen du vertraust: Die KI liest dort fremde Inhalte und arbeitet auf diesem Rechner mit deinen Rechten.':
      'For example to look at a website as a reference for colours, texts or style. Applies from the next request. Only open pages you trust: the AI reads foreign content there and works on this computer with your rights.',
    'Internetzugriff eingeschaltet.': 'Internet access switched on.',
    'Internetzugriff ausgeschaltet.': 'Internet access switched off.',
    'Unbekannte Einstellung für den Internetzugriff.': 'Unknown setting for internet access.',
    '3D': '3D',
    'Keine Einstellung angegeben.': 'No setting given.',
    'Die KI darf echte 3D-Szenen bauen': 'The AI may build real 3D scenes',
    'Für räumliche Gegenstände, Drehungen und Kamerafahrten. Gilt ab dem nächsten Auftrag. 3D-Videos brauchen beim Rendern deutlich länger, vor allem in voller Auflösung.': 'For three-dimensional objects, rotations and camera moves. Applies from the next request. 3D videos take considerably longer to render, especially at full resolution.',
    '3D eingeschaltet.': '3D switched on.',
    '3D ausgeschaltet.': '3D switched off.',
    'Unbekannte Einstellung für 3D.': 'Unknown setting for 3D.',
    'Der 3D-Baustein fehlt. Starte den Installer des Motion Studios erneut, dann lässt sich 3D einschalten.': 'The 3D component is missing. Run the Motion Studio installer again, then 3D can be switched on.',
    'Öffnet die Webseite: {0}': 'Opens the web page: {0}',
    'Lässt einen Helfer einen Teil erledigen': 'Has a helper do part of the work',
    'Einstellungen': 'Settings',
    'Standardstimme': 'Default voice',
    'Probe hören': 'Play sample',
    'Probe wird erzeugt …': 'Creating sample …',
    'Stimme gespeichert.': 'Voice saved.',
    'weiblich': 'female',
    'männlich': 'male',
    'Die Hörprobe wird über deinen Google-Schlüssel erzeugt und von Google berechnet.': 'The sample is created with your Google key and billed by Google.',
    'Unbekannte Stimme.': 'Unknown voice.',
    'Es wird gerade schon eine Hörprobe erzeugt.': 'A sample is already being created.',
    'Das Werkzeug für die Sprecherstimme fehlt. Bitte den Installer erneut starten.': 'The narrator voice tool is missing. Please run the installer again.',
    'Der Dienst für die Sprecherstimme antwortet nicht. Bitte später erneut versuchen.': 'The narrator voice service is not responding. Please try again later.',
    'Das Werkzeug für die Sprecherstimme ließ sich nicht starten.': 'The narrator voice tool could not be started.',
    'Die Sprecherstimme meldet einen Fehler.': 'The narrator voice reports an error.',
    'Die Stimmenliste ließ sich nicht lesen.': 'The list of voices could not be read.',
    'Die Hörprobe ließ sich nicht erzeugen.': 'The sample could not be created.',
    'Die Stimmenliste ist nicht erreichbar: {0}': 'The list of voices cannot be reached: {0}',
    'Die Hörprobe ließ sich nicht abspielen.': 'The sample could not be played.',
    // Meldungen von tools/sprecher.py (Stimmenliste und Hörprobe)
    'Die Sprachausgabe von Microsoft ist nicht erreichbar ({0}). Besteht eine Internetverbindung?': 'Microsoft\'s speech service cannot be reached ({0}). Is there an internet connection?',
    'Microsoft hat keinen Ton geliefert. Gibt es die Stimme „{0}“?': 'Microsoft returned no audio. Does the voice "{0}" exist?',
    'Für die Google-Stimme fehlt der API-Schlüssel. Bitte im Motion Studio unter „Einstellungen“ → „Sprecherstimme“ eintragen oder den Dienst „edge“ verwenden.': 'The API key for the Google voice is missing. Please enter it in the Motion Studio under "Settings" → "Narrator voice" or use the Microsoft service.',
    'Google lehnt den API-Schlüssel ab. Bitte im Motion Studio unter „Einstellungen“ → „Sprecherstimme“ prüfen.': 'Google rejects the API key. Please check it in the Motion Studio under "Settings" → "Narrator voice".',
    'Das Tageslimit der Google-Stimme ist erreicht. Bereits erzeugte Abschnitte bleiben gespeichert. Später erneut starten oder den Dienst „edge“ verwenden.': 'The daily limit of the Google voice has been reached. Sections already created are kept. Try again later or use the Microsoft service.',
    'Das Guthaben des Google-Kontos ist aufgebraucht. Bitte in Google AI Studio aufladen oder den Dienst „edge“ verwenden.': 'The Google account has no credit left. Please top it up in Google AI Studio or use the Microsoft service.',
    'Die Google-Stimme ist nicht erreichbar: {0}': 'The Google voice cannot be reached: {0}',
    'Das Paket edge-tts fehlt. Bitte den Installer des Motion Studios erneut starten.': 'The package edge-tts is missing. Please run the Motion Studio installer again.',
    'Das Paket google-genai fehlt. Bitte den Installer des Motion Studios erneut starten.': 'The package google-genai is missing. Please run the Motion Studio installer again.',
    'ffmpeg wurde nicht gefunden.': 'ffmpeg was not found.',
    'ffmpeg meldet einen Fehler: {0}': 'ffmpeg reports an error: {0}',
  };

  // Absätze mit Links oder Code: als Ganzes übersetzt (feste, vertrauenswürdige Texte).
  const EN_HTML = {
    'presets-file': 'Your own templates are saved as <code>presets.json</code> in the studio folder.',
    'placeholder-tip': 'Tip: Write placeholders in square brackets, e.g. <code>[Product]</code>. When you use the template, the studio asks for them in a form.',
    'voice-key-help': 'You can get the key in <a href="https://aistudio.google.com/apikey" target="_blank" rel="noopener noreferrer">Google AI Studio</a>. It stays on this computer. Google bills usage through your account.',
    'disclaimer': 'Use at your own risk: Claude works autonomously on your computer, and AI results can be wrong. Details in the <a href="https://github.com/normannormalmann/Claude-Motionreel-Generator-CMG/blob/main/README.en.md#disclaimer" target="_blank" rel="noopener noreferrer">disclaimer</a>.',
  };

  const BUILTIN_EN = {
    'builtin-showreel': {
      name: 'Showreel',
      text: 'Create a 15-second motion design showreel for a fictional design studio.\n'
        + 'Format of the final version: 1920 × 1080 pixels, 30 fps.\n'
        + 'Style: editorial, precise, large typography, cream background, black text and orange accents.\n'
        + 'Plan five scenes with different motion ideas. Start without audio for now.\n\n'
        + 'Read CLAUDE.md and check the available tools. Then create:\n'
        + '1. The HTML animation with window.seek(timeInSeconds).\n2. A Python render script using Playwright.\n'
        + '3. A contact sheet of the key moments.\n'
        + '4. After at most two rounds of visual corrections, a preview as MP4 at 960 × 540 pixels.\n\n'
        + 'Actually check the generated frames. Pay attention to readable text and clean scene transitions.\n'
        + 'We’ll create the final version in full resolution once I like the preview.',
    },
    'builtin-produktfilm': {
      name: 'Product film',
      text: 'Create a 20-second product film for [Product].\n\n'
        + 'Target audience: [Audience]\nKey message: [Benefit]\nEnding: [Call to action]\n\n'
        + '0–4 seconds: show the problem.\n4–9 seconds: introduce the product.\n'
        + '9–15 seconds: demonstrate the most important feature.\n15–20 seconds: benefit and ending.\n\n'
        + 'Show me the scene plan first. Start rendering once I approve the plan.',
    },
    'builtin-reel': {
      name: 'Instagram Reel',
      text: 'Create an Instagram Reel about [Topic].\n'
        + 'The first second must grab attention immediately.\n'
        + 'Keep all text large, short and inside the safe zone (leave 250 pixels free at the top and bottom).\n'
        + 'End with this call to action: [Call to action].',
    },
    'builtin-szene': {
      name: 'Change a scene',
      text: 'Only revise the second scene:\nThe text should stay on screen 0.5 seconds longer.\n'
        + 'Reduce the overshoot of the letters.\nThen create a new preview.',
    },
    'builtin-erklaervideo': {
      name: 'Explainer video',
      text: 'Create an explainer video about [Topic].\n\n'
        + 'Target audience: [Audience]\nKey message: [What should stick?]\n'
        + 'Length: about 60 seconds, with narrator voice and subtitles.\n\n'
        + 'Start with a hook, explain one insight per scene and end with the key message.\n'
        + 'Show me the plan with the narration text first. Create the preview only after I approve it.',
    },
    'builtin-erklaervideo-material': {
      name: 'Explainer from material',
      text: 'Create an explainer video from this material:\n[Paste text or name a file in assets]\n\n'
        + 'Target audience: [Audience]\nLength: about 90 seconds, with narrator voice and subtitles.\n\n'
        + 'Use only facts from the material and do not invent anything. Pick the three most important points.\n'
        + 'Show me the plan with the narration text first. Create the preview only after I approve it.',
    },
    'builtin-daten': {
      name: 'Data story',
      text: 'Create a data story as a video, about 30 seconds, without narration.\n\n'
        + 'Data: [Paste numbers or name a file in assets]\nMessage: [What do the numbers show?]\n'
        + 'Source: [Source]\n\n'
        + 'Build the chart step by step, so each step makes one statement.\n'
        + 'Label the axes, highlight the most important number in large type and show the source in small type at the end.\n'
        + 'Use only the numbers I gave you.',
    },
    'builtin-anleitung': {
      name: 'Step-by-step guide',
      text: 'Create a step-by-step guide as a video: [What can people do afterwards?]\n\n'
        + 'Steps:\n[One step per line]\n\n'
        + 'With narrator voice and subtitles. One scene per step with the step number and a progress indicator.\n'
        + 'End with an overview of all steps.\n'
        + 'Show me the plan with the narration text first. Create the preview only after I approve it.',
    },
    'builtin-musik': {
      name: 'Add music',
      text: 'Add assets/music.mp3 as music.\nAlign important transitions with the rhythm.\n'
        + 'Fade out the music at the end.\nCreate a new preview with sound (video H.264, audio AAC).',
    },
  };

  function detect() {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (LANGUAGES.includes(stored)) return stored;
    } catch (error) { /* ohne Speicher: Browsersprache */ }
    return /^de\b/i.test(navigator.language || '') ? 'de' : 'en';
  }

  const lang = detect();
  // Nur eigene Einträge zählen – sonst fände z. B. ein Dateiname "constructor" etwas aus Object.prototype.
  const lookup = (table, key) => (Object.prototype.hasOwnProperty.call(table, key) ? table[key] : undefined);

  const fill = (text, args) => text.replace(/\{(\d+)\}/g, (match, index) => (
    args[index] === undefined ? match : String(args[index])));

  /** Übersetzt einen deutschen Ausgangstext; {0}, {1} … werden durch args ersetzt. */
  function t(text, ...args) {
    return fill((lang === 'en' && lookup(EN, text)) || text, args);
  }

  const escapeRegex = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const TEMPLATES = Object.keys(EN).filter((key) => /\{\d+\}/.test(key)).map((key) => {
    const order = [...key.matchAll(/\{(\d+)\}/g)].map((m) => Number(m[1]));
    const pattern = escapeRegex(key).replace(/\\\{\d+\\\}/g, '([\\s\\S]+?)');
    return { key, order, regex: new RegExp(`^${pattern}$`) };
  });

  /** Übersetzt einen fertigen Text vom Server, auch mit eingesetzten Werten (z. B. Dateinamen). */
  function server(text, depth = 0) {
    if (lang !== 'en' || typeof text !== 'string' || !text) return text;
    const exact = lookup(EN, text);
    if (exact) return exact;
    if (depth >= MAX_NESTING) return text;
    for (const template of TEMPLATES) {
      const match = template.regex.exec(text);
      if (!match) continue;
      const args = [];
      template.order.forEach((index, position) => { args[index] = server(match[position + 1], depth + 1); });
      return fill(EN[template.key], args);
    }
    return text;
  }

  const ATTRIBUTES = ['placeholder', 'title', 'aria-label'];

  /** Übersetzt die festen Texte der Seite einmal beim Start. */
  function applyToPage(root = document.body) {
    document.documentElement.lang = lang;
    if (lang !== 'en') return;
    root.querySelectorAll('[data-i18n-html]').forEach((element) => {
      const html = lookup(EN_HTML, element.dataset.i18nHtml);
      if (html) element.innerHTML = html;
    });
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const trimmed = node.nodeValue.trim();
      const english = trimmed && lookup(EN, trimmed);
      if (english) node.nodeValue = node.nodeValue.replace(trimmed, english);
    }
    root.querySelectorAll('*').forEach((element) => {
      ATTRIBUTES.forEach((name) => {
        const value = element.getAttribute(name);
        const english = value && lookup(EN, value);
        if (english) element.setAttribute(name, english);
      });
    });
  }

  function localizePreset(preset) {
    const english = lang === 'en' && preset.builtin && lookup(BUILTIN_EN, preset.id);
    return english ? Object.assign({}, preset, english) : preset;
  }

  function setLanguage(next) {
    if (!LANGUAGES.includes(next) || next === lang) return;
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch (error) {
      return false; // Ohne Browser-Speicher würde die Seite nach dem Neuladen wieder die alte Sprache zeigen.
    }
    window.location.reload();
    return true;
  }

  window.CMGI18n = {
    lang,
    locale: lang === 'en' ? 'en-GB' : 'de-DE',
    t,
    server,
    applyToPage,
    localizePreset,
    setLanguage,
  };
})();
