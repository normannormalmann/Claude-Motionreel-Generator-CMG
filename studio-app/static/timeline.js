// Zeitleiste unter einem Video: Szenen auswählen und genau sagen, was sich darin ändern soll.
// Die Szenen liefert der Server aus <name>.szenen.json, die tools/rendern.py neben das Video legt.
(() => {
  'use strict';

  const { t } = window.CMGI18n;

  function make(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  /** „Szene 2: Die helle Hälfte“ (0:05–0:10) – so steht die Szene im Auftrag. */
  function sceneLabel(scene, timeLabel) {
    return t('„{0}“ ({1}–{2})', scene.name, timeLabel(scene.start), timeLabel(scene.end));
  }

  /** Auf dem schmalen Knopf zählt jedes Zeichen: „Szene 2: Die helle Hälfte“ → „2 · Die helle Hälfte“. */
  function shortLabel(scene, index) {
    const name = scene.name.replace(/^(szene|scene)\s*\d+\s*[:.–-]?\s*/i, '') || scene.name;
    return `${index + 1} · ${name}`;
  }

  function sceneAt(scenes, seconds) {
    return scenes.find((scene) => seconds >= scene.start && seconds < scene.end) || null;
  }

  /** Eine Liste anklickbarer Einträge (gesprochene Sätze oder Texte im Bild) mit Überschrift. */
  function choiceList(title, entries, className, onChoose) {
    const group = make('div', 'timeline-group');
    if (!entries.length) return group;
    group.append(make('span', 'timeline-group-title', title));
    const list = make('div', className);
    entries.forEach((entry) => {
      const button = make('button', 'timeline-choice', entry);
      button.type = 'button';
      button.title = t('Übernimmt genau diese Stelle in den Auftrag');
      button.addEventListener('click', () => onChoose(entry));
      list.append(button);
    });
    group.append(list);
    return group;
  }

  function detailElement(scene, file, tools) {
    const label = sceneLabel(scene, tools.timeLabel);
    const detail = make('div', 'timeline-detail');
    const head = make('div', 'timeline-head');
    head.append(make('strong', '', scene.name),
      make('span', 'timeline-range', `${tools.timeLabel(scene.start)}–${tools.timeLabel(scene.end)}`));
    const change = make('button', 'ghost small timeline-change', t('Diese Szene ändern'));
    change.type = 'button';
    change.title = t('Übernimmt die Szene in den Auftrag');
    change.addEventListener('click', () => tools.insert(t('In der Szene {0} von {1}: ', label, file.name)));
    head.append(change);
    detail.append(head,
      choiceList(t('Gesprochen'), scene.spoken, 'timeline-spoken', (sentence) =>
        tools.insert(t('In der Szene {0} von {1}, beim Satz „{2}“: ', label, file.name, sentence))),
      choiceList(t('Texte im Bild'), scene.texts, 'timeline-texts', (text) =>
        tools.insert(t('In der Szene {0} von {1}, beim Text „{2}“: ', label, file.name, text))));
    if (scene.spoken.length || scene.texts.length) {
      detail.append(make('p', 'timeline-hint', t('Klicke auf einen Satz oder Text, um genau ihn anzusprechen.')));
    }
    return detail;
  }

  /**
   * Zeitleiste für ein Video.
   * @param {{name: string, duration: number, scenes: Array<{name: string, start: number, end: number, spoken: string[], texts: string[]}>}} file
   * @param {HTMLVideoElement} video
   * @param {{insert: (line: string) => void, timeLabel: (seconds: number) => string}} tools
   */
  function element(file, video, tools) {
    const root = make('div', 'timeline');
    const bar = make('div', 'timeline-bar');
    bar.setAttribute('role', 'group');
    bar.setAttribute('aria-label', t('Szenen von {0}', file.name));
    const playhead = make('span', 'timeline-playhead');
    const holder = make('div', 'timeline-holder');
    let selected = null;

    const buttons = file.scenes.map((scene, index) => {
      const button = make('button', 'timeline-scene', shortLabel(scene, index));
      button.type = 'button';
      button.style.flexGrow = String(Math.max(scene.end - scene.start, 0.01));
      button.title = `${scene.name} · ${tools.timeLabel(scene.start)}–${tools.timeLabel(scene.end)}`;
      button.addEventListener('click', () => {
        video.pause();
        // Ein Stück hinter dem Schnitt: Dort ist die Szene schon zu sehen, nicht mehr der Übergang.
        video.currentTime = scene.start + Math.min(0.5, (scene.end - scene.start) / 2);
        select(scene);
      });
      bar.append(button);
      return button;
    });
    bar.append(playhead);

    function select(scene) {
      selected = scene;
      buttons.forEach((button, index) => {
        const chosen = file.scenes[index] === scene;
        button.classList.toggle('is-selected', chosen);
        button.setAttribute('aria-pressed', String(chosen));
      });
      holder.replaceChildren(detailElement(scene, file, tools));
    }

    function follow() {
      const running = sceneAt(file.scenes, video.currentTime);
      buttons.forEach((button, index) => button.classList.toggle('is-playing', file.scenes[index] === running));
      playhead.style.left = `${Math.min(100, Math.max(0, video.currentTime / file.duration * 100))}%`;
      // Beim Abspielen wandert die Auswahl mit; im Stand bleibt, was die Person gewählt hat.
      if (running && running !== selected && !video.paused) select(running);
    }
    video.addEventListener('timeupdate', follow);
    video.addEventListener('seeked', follow);

    root.append(make('span', 'timeline-title', t('Szenen – klicke eine an, um sie zu ändern')), bar, holder);
    follow();
    return root;
  }

  window.CMGTimeline = { element };
})();
