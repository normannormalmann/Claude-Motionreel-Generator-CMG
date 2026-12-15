// Dialog „Einstellungen“: Sprache der Oberfläche und die Sprecherstimme (Dienst, Sprache, Stimme, Hörprobe).
(() => {
  'use strict';

  const I18N = window.CMGI18n;
  const { t } = I18N;
  const $ = (id) => document.getElementById(id);
  const GENDERS = { Female: 'weiblich', Male: 'männlich' };
  const state = { voice: null, wantsGoogle: false, listKey: '', audio: null, audioUrl: null, sampleRun: 0 };
  let tools = { api: null, postJson: null, toast: () => {} };

  function showVoice(status) {
    state.voice = status;
    $('voice-service').value = state.wantsGoogle ? 'google' : status.service;
    $('voice-language').value = status.language || '';
    $('voice-key-box').hidden = status.service !== 'google' && !state.wantsGoogle;
    $('voice-key-remove').hidden = status.key_source !== 'studio';
    const texts = {
      studio: t('Ein Google-Schlüssel ist hinterlegt.'),
      system: t('Der Google-Schlüssel kommt aus den Einstellungen deines Computers (GEMINI_API_KEY).'),
    };
    $('voice-status').textContent = texts[status.key_source] || '';
    showNote('');
    selectVoice(status.voice);
  }

  // Zeile unter der Stimmenwahl: ein Problem mit der Liste – sonst der Kostenhinweis bei Google.
  function showNote(problem) {
    const google = state.voice && state.voice.service === 'google';
    $('voice-sample-note').textContent = problem
      || (google ? t('Die Hörprobe wird über deinen Google-Schlüssel erzeugt und von Google berechnet.') : '');
  }

  /** Lesbarer Name: "de-DE-KatjaNeural" → "Katja · de-DE · weiblich". */
  function voiceLabel(voice) {
    const match = /^([a-z]{2,3}-[A-Za-z]{2,4})-(.+?)(Neural)?$/.exec(voice.name);
    const parts = match ? [match[2], match[1]] : [voice.name];
    if (GENDERS[voice.gender]) parts.push(t(GENDERS[voice.gender]));
    return parts.join(' · ');
  }

  // Eine gespeicherte Stimme bleibt wählbar, auch wenn die Liste (noch) nicht geladen ist.
  function selectVoice(name) {
    const select = $('voice-name');
    if (name && !Array.from(select.options).some((option) => option.value === name)) {
      select.append(new Option(voiceLabel({ name, gender: '' }), name));
    }
    select.value = name || '';
  }

  function showVoices(voices) {
    const standard = new Option(t('Standardstimme'), '');
    $('voice-name').replaceChildren(standard, ...voices.map((voice) => new Option(voiceLabel(voice), voice.name)));
    selectVoice(state.voice ? state.voice.voice : '');
  }

  // Die Liste hängt von Dienst und Sprache ab; sie wird nur geholt, wenn sich eines davon geändert hat.
  async function loadVoices() {
    if (!state.voice) return;
    const key = `${state.voice.service}|${state.voice.language}`;
    if (key === state.listKey) return;
    state.listKey = key;
    try {
      const data = await tools.api(`/api/voice/voices?lang=${I18N.lang}`);
      if (key !== state.listKey) return;
      showVoices(data.voices || []);
      showNote('');
    } catch (error) {
      if (key !== state.listKey) return;
      // Der Hinweis steht im Dialog und nicht als Meldung, damit er „Gespeichert“ nicht überdeckt.
      state.listKey = '';
      showVoices([]);
      showNote(error.message);
    }
  }

  async function loadVoice() {
    state.wantsGoogle = false;
    try {
      showVoice(await tools.api('/api/voice'));
    } catch (error) { /* Die Einstellung ist optional. */ }
  }

  async function saveVoice(changes, message) {
    try {
      state.wantsGoogle = false;
      showVoice(await tools.postJson('/api/voice', changes));
      $('voice-key').value = '';
      tools.toast(message);
      loadVoices();
    } catch (error) {
      tools.toast(error.message);
      if (state.voice) showVoice(state.voice);
    }
  }

  function chooseVoiceService() {
    const service = $('voice-service').value;
    // Google ohne Schlüssel: erst das Eingabefeld zeigen, gespeichert wird mit dem Schlüssel.
    // Das gilt auch, solange die Einstellung noch lädt und unbekannt ist, ob es einen Schlüssel gibt.
    if (service === 'google' && !(state.voice && state.voice.has_key)) {
      state.wantsGoogle = true;
      $('voice-key-box').hidden = false;
      $('voice-key').focus();
      return;
    }
    saveVoice({ service }, t('Sprecherstimme gespeichert.'));
  }

  function saveVoiceKey() {
    const key = $('voice-key').value.trim();
    if (!key) { tools.toast(t('Bitte den Google-Schlüssel einfügen.')); return; }
    saveVoice({ service: 'google', google_key: key }, t('Google-Schlüssel gespeichert.'));
  }

  function stopSample() {
    state.sampleRun += 1; // eine noch laufende Anfrage spielt ihr Ergebnis nicht mehr ab
    if (state.audio) state.audio.pause();
    if (state.audioUrl) URL.revokeObjectURL(state.audioUrl);
    state.audio = null;
    state.audioUrl = null;
  }

  // Die Probe kommt als Tondatei zurück, nicht als JSON – deshalb eine eigene Anfrage.
  async function playSample() {
    const button = $('voice-sample');
    stopSample();
    const run = state.sampleRun;
    button.disabled = true;
    button.textContent = t('Probe wird erzeugt …');
    try {
      const response = await fetch('/api/voice/sample', {
        method: 'POST', credentials: 'same-origin',
        headers: { 'X-Studio-Request': '1', 'Content-Type': 'application/json' },
        body: JSON.stringify({ voice: $('voice-name').value, lang: I18N.lang }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(I18N.server(data.error) || t('Unbekannter Fehler'));
      }
      const sound = await response.blob();
      if (run !== state.sampleRun || $('settings').hidden) return;
      state.audioUrl = URL.createObjectURL(sound);
      state.audio = new Audio(state.audioUrl);
      await state.audio.play().catch(() => { throw new Error(t('Die Hörprobe ließ sich nicht abspielen.')); });
    } catch (error) {
      tools.toast(error instanceof TypeError ? t('Verbindung zum Studio unterbrochen. Bitte „Motion Studio“ neu starten.') : error.message);
    } finally {
      button.disabled = false;
      button.textContent = t('Probe hören');
    }
  }

  function close() {
    $('settings').hidden = true;
    stopSample();
  }

  // ------------------------------------------------------------ Internet

  // Schalter im Dialog: Häkchen, Name der Einstellung beim Server, Meldungen nach dem Umschalten.
  const SWITCHES = [
    { box: 'internet-allowed', key: 'internet', on: 'Internetzugriff eingeschaltet.', off: 'Internetzugriff ausgeschaltet.' },
    { box: 'three-d-allowed', key: 'drei_d', on: '3D eingeschaltet.', off: '3D ausgeschaltet.' },
  ];

  async function loadSwitches() {
    const boxes = SWITCHES.map((entry) => $(entry.box));
    // Bis der gespeicherte Stand da ist, lässt sich nichts umschalten – sonst überschreibt die Antwort die Wahl.
    boxes.forEach((box) => { box.disabled = true; });
    try {
      const saved = await tools.api('/api/settings');
      SWITCHES.forEach((entry, index) => { boxes[index].checked = saved[entry.key] === true; });
    } catch (error) { /* Ohne Antwort bleiben die Schalter aus – das ist auch der Standard. */ }
    boxes.forEach((box) => { box.disabled = false; });
  }

  async function saveSwitch(entry) {
    const box = $(entry.box);
    const wanted = box.checked;
    try {
      const saved = await tools.postJson('/api/settings', { [entry.key]: wanted });
      box.checked = saved[entry.key] === true;
      tools.toast(t(box.checked ? entry.on : entry.off));
    } catch (error) {
      box.checked = !wanted;
      tools.toast(error.message);
    }
  }

  async function open() {
    $('settings').hidden = false;
    $('settings-close').focus();
    loadSwitches();
    await loadVoice();
    loadVoices();
  }

  function init(given) {
    tools = given;
    $('settings-open').addEventListener('click', open);
    $('settings-close').addEventListener('click', close);
    $('settings').addEventListener('click', (event) => { if (event.target === $('settings')) close(); });
    document.addEventListener('keydown', (event) => { if (event.key === 'Escape') close(); });
    SWITCHES.forEach((entry) => $(entry.box).addEventListener('change', () => saveSwitch(entry)));
    $('voice-service').addEventListener('change', chooseVoiceService);
    $('voice-language').addEventListener('change', () => saveVoice(
      { language: $('voice-language').value }, t('Sprache der Sprecherstimme gespeichert.')));
    $('voice-name').addEventListener('change', () => saveVoice(
      { voice: $('voice-name').value }, t('Stimme gespeichert.')));
    $('voice-sample').addEventListener('click', playSample);
    $('voice-key-save').addEventListener('click', saveVoiceKey);
    $('voice-key-remove').addEventListener('click', () => saveVoice(
      { service: 'edge', google_key: '' }, t('Google-Schlüssel entfernt. Die Sprecherstimme kommt jetzt von Microsoft.')));
    loadVoice();
  }

  window.CMGSettings = { init };
})();
