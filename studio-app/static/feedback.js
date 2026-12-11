// Rückmeldung direkt am Video: die aktuelle Stelle oder ein Bild der Kontaktübersicht in den Auftrag übernehmen.
(() => {
  'use strict';

  // tools/rendern.py legt neben <name>.mp4 die Übersicht <name>_kontakt.jpg: zwölf Bilder in vier Spalten,
  // gleichmäßig über das Video verteilt (jeweils in der Mitte ihres Zwölftels).
  const SHEET_SUFFIX = '_kontakt';
  const SHEET_COLUMNS = 4;
  const SHEET_FRAMES = 12;
  const { t } = window.CMGI18n;
  const Timeline = window.CMGTimeline;
  let options = { prompt: null, toast: () => {} };

  const stem = (name) => name.replace(/\.[a-z0-9]+$/i, '');

  /** Sekunden als Zeitangabe, wie man sie im Player liest: 72.4 → "1:12". */
  function timeLabel(seconds) {
    const whole = Math.max(0, Math.floor(Number.isFinite(seconds) ? seconds : 0));
    return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
  }

  /** Hängt eine Zeile an den Auftrag an und setzt die Schreibmarke dahinter. */
  function insert(line) {
    const prompt = options.prompt;
    const before = prompt.value.trimEnd();
    prompt.value = (before ? before + '\n' : '') + line;
    prompt.focus();
    prompt.setSelectionRange(prompt.value.length, prompt.value.length);
  }

  function mention(file, seconds) {
    insert(t('Bei {0} in {1}: ', timeLabel(seconds), file.name));
  }

  /** Die Kontaktübersicht, die zu einem Video gehört (oder undefined). */
  function sheetFor(video, files) {
    const wanted = stem(video.name) + SHEET_SUFFIX;
    return files.find((file) => file.type === 'image' && stem(file.name) === wanted);
  }

  function sheetMoment(event, image, duration) {
    const box = image.getBoundingClientRect();
    const rows = SHEET_FRAMES / SHEET_COLUMNS;
    const column = Math.min(SHEET_COLUMNS - 1, Math.max(0, Math.floor((event.clientX - box.left) / box.width * SHEET_COLUMNS)));
    const row = Math.min(rows - 1, Math.max(0, Math.floor((event.clientY - box.top) / box.height * rows)));
    return duration * (row * SHEET_COLUMNS + column + 0.5) / SHEET_FRAMES;
  }

  function sheetElement(sheet, file, video, url) {
    const figure = document.createElement('figure');
    figure.className = 'contact-sheet';
    const image = document.createElement('img');
    image.loading = 'lazy';
    image.alt = t('Kontaktübersicht von {0}', file.name);
    image.src = url(sheet);
    const caption = document.createElement('figcaption');
    caption.textContent = t('Klicke auf ein Bild, um diese Stelle anzusprechen.');
    image.addEventListener('click', (event) => {
      if (!Number.isFinite(video.duration) || video.duration <= 0) {
        options.toast(t('Das Video lädt noch. Bitte gleich noch einmal klicken.'));
        return;
      }
      const moment = sheetMoment(event, image, video.duration);
      video.pause();
      video.currentTime = moment;
      mention(file, moment);
    });
    figure.append(image, caption);
    return figure;
  }

  /** Ergänzt eine Videokarte um „Hier ändern“ und – falls vorhanden – Szenen-Zeitleiste und Kontaktübersicht. */
  function decorate(card, actions, file, sheet, url) {
    const video = card.querySelector('video');
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'ghost small';
    button.textContent = t('Hier ändern');
    button.title = t('Übernimmt die aktuelle Stelle des Videos in den Auftrag');
    button.addEventListener('click', () => { video.pause(); mention(file, video.currentTime); });
    actions.append(button);
    if (file.scenes && file.scenes.length) card.append(Timeline.element(file, video, { insert, timeLabel }));
    if (sheet) card.append(sheetElement(sheet, file, video, url));
  }

  window.CMGFeedback = {
    init(given) { options = given; },
    decorate,
    sheetFor,
    timeLabel,
  };
})();
