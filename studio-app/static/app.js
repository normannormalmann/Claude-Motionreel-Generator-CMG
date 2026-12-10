(() => {
  'use strict';

  const IDLE_POLL_MS = 15000;
  const BUSY_FILES_MS = 6000;
  const LOGIN_POLL_MS = 1500;
  // Der Server hält Abfragen höchstens 20 s offen (LONG_POLL_SECONDS); danach gilt eine Abfrage als hängend.
  const STATE_TIMEOUT_MS = 35000;
  const FILES_TIMEOUT_MS = 15000;
  const MAX_THUMBS = 9;
  const UPDATE_CHECK_MS = 6 * 60 * 60 * 1000;
  const UPDATE_GIVE_UP_MS = 30 * 60 * 1000;
  const SEARCH_DELAY_MS = 250;
  const DEFAULT_MODEL = 'opus';
  const SUPPORT_HINT_KEY = 'studio-support-hint-shown';
  const DRAFT_KEY = 'studio-draft';
  // Mit dieser letzten Zeile kennzeichnet die KI einen Ablaufplan, der auf die Freigabe wartet.
  const PLAN_MARK = '<<ABLAUFPLAN>>';
  const REPO_URL = 'https://github.com/normannormalmann/Claude-Motionreel-Generator-CMG';
  const COFFEE_URL = 'https://buymeacoffee.com/normanschou';
  const ENGINES = {
    claude: {
      label: 'Claude',
      loginTitle: window.CMGI18n.t('Bei Claude anmelden'),
      loginIntro: window.CMGI18n.t('Damit Claude für dich arbeiten kann, melde dich einmalig mit deinem Claude-Konto an. Dein Browser öffnet sich dafür.'),
      missing: window.CMGI18n.t('Claude Code wurde nicht gefunden. Bitte den Installer erneut starten.'),
      usesCode: true,
    },
    codex: {
      label: 'ChatGPT',
      loginTitle: window.CMGI18n.t('Bei ChatGPT anmelden'),
      loginIntro: window.CMGI18n.t('Damit ChatGPT (über Codex) für dich arbeiten kann, melde dich einmalig mit deinem ChatGPT-Konto an, z. B. Plus oder Pro. Dein Browser öffnet sich dafür.'),
      missing: window.CMGI18n.t('Codex wurde nicht gefunden. Bitte den Installer erneut starten, er richtet Codex mit ein.'),
      usesCode: false,
    },
  };

  const $ = (id) => document.getElementById(id);
  const I18N = window.CMGI18n;
  const { t } = I18N;
  const state = {
    next: 0, busy: false, startedAt: 0, wake: null, videoSignature: '', knownVideos: null,
    loginTimer: null, loginEngine: 'claude', runEngine: null, assets: [], update: null, updating: false,
    chatGeneration: 0, searchTimer: null, epoch: null, voice: null, voiceWantsGoogle: false,
  };

  const engineOf = (model) => (model.startsWith('codex') ? 'codex' : 'claude');
  const currentEngine = () => engineOf($('model').value);

  // ------------------------------------------------------------ Hilfen

  class RequestTimeoutError extends Error {}

  const sleep = (ms) => new Promise((resolve) => {
    const timer = setTimeout(resolve, ms);
    state.wake = () => { clearTimeout(timer); resolve(); };
  });

  // Die Anmeldung beim Studio läuft über ein HttpOnly-Cookie; der Kopf-Eintrag schützt vor fremden Seiten.
  // timeoutMs bricht hängende Abfragen ab (Safari wartet sonst unbegrenzt auf eine freie Verbindung).
  async function api(path, options = {}, timeoutMs = 0) {
    const headers = Object.assign({ 'X-Studio-Request': '1' }, options.headers || {});
    const controller = timeoutMs ? new AbortController() : null;
    const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
    let response;
    let data;
    try {
      response = await fetch(path, Object.assign({}, options, {
        headers, credentials: 'same-origin', signal: controller ? controller.signal : options.signal,
      }));
      data = await response.json().catch(() => ({}));
    } catch (error) {
      if (error && error.name === 'AbortError') throw new RequestTimeoutError();
      throw error;
    } finally {
      clearTimeout(timer);
    }
    if (response.status === 403) throw new Error(t('Bitte öffne das Studio erneut über das Symbol „Motion Studio“.'));
    if (!response.ok) throw new Error(I18N.server(data.error) || t('Unbekannter Fehler'));
    return data;
  }

  const postJson = (path, body) => api(path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}),
  });

  function toast(text) {
    const element = $('toast');
    element.textContent = text;
    element.hidden = false;
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => { element.hidden = true; }, 4500);
  }

  const escapeHtml = (text) => text.replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  const inline = (text) => text
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

  // Kleiner, sicherer Markdown-Renderer: Text wird zuerst vollständig maskiert.
  function renderMarkdown(text) {
    const LIST_ITEM = /^\s*([-*]|\d+\.)\s+/;
    let html = '';
    escapeHtml(text).split(/```[\w-]*\n?([\s\S]*?)```/g).forEach((part, index) => {
      if (index % 2 === 1) { html += `<pre><code>${part}</code></pre>`; return; }
      part.split(/\n{2,}/).forEach((block) => {
        const lines = block.split('\n').filter((line) => line.trim());
        if (!lines.length) return;
        if (lines.every((line) => LIST_ITEM.test(line))) {
          html += '<ul>' + lines.map((l) => `<li>${inline(l.replace(LIST_ITEM, ''))}</li>`).join('') + '</ul>';
        } else if (lines.length === 1 && /^#{1,4}\s/.test(lines[0])) {
          html += `<h3>${inline(lines[0].replace(/^#+\s*/, ''))}</h3>`;
        } else {
          html += `<p>${lines.map(inline).join('<br>')}</p>`;
        }
      });
    });
    return html;
  }

  const formatSize = (bytes) => (bytes > 1048576 ? `${(bytes / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`);
  const formatTime = (seconds) => new Date(seconds * 1000).toLocaleString(I18N.locale, { dateStyle: 'short', timeStyle: 'short' });
  const mediaUrl = (file) => `${file.url}?v=${file.modified}`;

  // ------------------------------------------------------------ Gespräch

  function renderItem(item) {
    const messages = $('messages');
    $('welcome').hidden = true;
    let element;
    if (item.kind === 'user') {
      element = document.createElement('div');
      element.className = 'msg msg-user';
      element.textContent = item.text;
      removePlanActions(); // Die Person hat geantwortet: Ältere Pläne warten nicht mehr auf die Freigabe.
    } else if (item.kind === 'assistant') {
      element = document.createElement('div');
      element.className = 'msg msg-assistant';
      element.innerHTML = renderMarkdown(item.text.split(PLAN_MARK).join('').trim());
      if (item.text.includes(PLAN_MARK)) {
        removePlanActions();
        element.append(planActions());
      }
    } else if (item.kind === 'note') {
      element = document.createElement('div');
      element.className = 'step step-note';
      element.textContent = I18N.server(item.text);
    } else if (item.kind === 'tool') {
      element = document.createElement('div');
      element.className = 'step';
      if (item.detail) {
        const details = document.createElement('details');
        const summary = document.createElement('summary');
        const pre = document.createElement('pre');
        summary.textContent = I18N.server(item.text);
        pre.textContent = item.detail;
        details.append(summary, pre);
        element.append(details);
      } else {
        element.textContent = I18N.server(item.text);
      }
    } else if (item.kind === 'done') {
      element = document.createElement('div');
      element.className = 'done-note';
      element.textContent = t('✓ Fertig');
      refreshFiles();
    } else if (item.kind === 'error') {
      element = document.createElement('div');
      element.className = 'msg msg-error';
      element.textContent = I18N.server(item.text);
      if (item.needs_login) showLogin(item.engine || currentEngine());
    }
    if (!element) return;
    const nearBottom = messages.scrollHeight - messages.scrollTop - messages.clientHeight < 120;
    messages.append(element);
    if (nearBottom || item.kind === 'user') messages.scrollTop = messages.scrollHeight;
  }

  function removePlanActions() {
    document.querySelectorAll('.plan-actions').forEach((actions) => actions.remove());
  }

  // Knopf unter einem Ablaufplan: Freigeben startet die Umsetzung; Änderungen schreibt man einfach ins Eingabefeld.
  function planActions() {
    const actions = document.createElement('div');
    actions.className = 'plan-actions';
    const approve = document.createElement('button');
    approve.type = 'button';
    approve.className = 'primary small';
    approve.textContent = t('Plan freigeben');
    approve.addEventListener('click', () => {
      if (state.busy) { toast(t('Es läuft gerade noch ein Auftrag.')); return; }
      sendMessage(t('Der Ablaufplan passt. Bitte setze ihn jetzt um und erstelle die Vorschau.'));
    });
    const hint = document.createElement('span');
    hint.textContent = t('Oder schreibe unten, was sich ändern soll.');
    actions.append(approve, hint);
    return actions;
  }

  function setBusy(busy) {
    if (busy && !state.busy) state.startedAt = Date.now();
    state.busy = busy;
    $('working').hidden = !busy;
    $('send').disabled = busy;
    if (!$('update').hidden && !state.updating && !$('update-start').hidden) {
      $('update-start').disabled = busy;
      $('update-status').textContent = busy ? t('Warte, bis der laufende Auftrag fertig ist.') : '';
    }
  }

  function updateWorkingText() {
    if (!state.busy) return;
    const seconds = Math.floor((Date.now() - state.startedAt) / 1000);
    const clock = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
    const label = ENGINES[state.runEngine || currentEngine()].label;
    $('working-text').textContent = t('{0} arbeitet … {1}', label, clock);
  }

  // Zeigt das (neue oder wieder geöffnete) Gespräch von vorn; laufende Abfragen des alten zählen nicht mehr.
  function reloadConversation() {
    state.chatGeneration += 1;
    state.epoch = null;
    $('messages').replaceChildren($('welcome'));
    $('welcome').hidden = false;
    state.next = 0;
    state.knownVideos = null;
    refreshFiles();
    if (state.wake) state.wake();
  }

  async function pollLoop() {
    for (;;) {
      try {
        const generation = state.chatGeneration;
        const data = await api(`/api/state?from=${state.next}${state.busy ? '&wait=1' : ''}`, {}, STATE_TIMEOUT_MS);
        if (generation !== state.chatGeneration) continue;
        // Ein anderer Tab hat ein neues Gespräch begonnen oder ein altes geöffnet.
        if (state.epoch !== null && data.epoch !== state.epoch) {
          state.epoch = data.epoch;
          reloadConversation();
          continue;
        }
        state.epoch = data.epoch;
        data.items.forEach(renderItem);
        state.next = data.next;
        setBusy(data.busy);
        if (!data.busy) await sleep(IDLE_POLL_MS);
      } catch (error) {
        // Eine hängende Abfrage wird still neu gestartet; sie ist kein Grund für eine Fehlermeldung.
        if (error instanceof RequestTimeoutError) continue;
        // Während eines Updates ist das Studio absichtlich kurz weg.
        if (!state.updating) {
          toast(error instanceof TypeError ? t('Verbindung zum Studio unterbrochen. Bitte „Motion Studio“ neu starten.') : error.message);
        }
        await sleep(5000);
      }
    }
  }

  async function sendMessage(message) {
    if (!message || state.busy) return false;
    try {
      await postJson('/api/chat', { message, model: $('model').value, lang: I18N.lang });
      state.runEngine = currentEngine();
      setBusy(true);
      if (state.wake) state.wake();
      return true;
    } catch (error) {
      toast(error.message);
      return false;
    }
  }

  async function sendPrompt(event) {
    event.preventDefault();
    if (await sendMessage($('prompt').value.trim())) $('prompt').value = '';
  }

  // Vorschauen heißen *_vorschau.mp4; die volle Auflösung gibt es nur auf ausdrückliche Anfrage.
  const isPreview = (file) => /_vorschau\.[a-z0-9]+$/i.test(file.name);

  function requestFinal(file) {
    if (state.busy) { toast(t('Es läuft gerade noch ein Auftrag.')); return; }
    sendMessage(t('Bitte erstelle jetzt die finale Version von {0} in voller Auflösung.', file.name));
  }

  // Der Sprachwechsel lädt die Seite neu. Ein noch nicht gesendeter Entwurf reist im Speicher dieses Tabs mit.
  function switchLanguage(next) {
    try { sessionStorage.setItem(DRAFT_KEY, $('prompt').value); } catch (error) { /* ohne Speicher */ }
    if (I18N.setLanguage(next) !== false) return;
    try { sessionStorage.removeItem(DRAFT_KEY); } catch (error) { /* ohne Speicher */ }
    $('lang').value = I18N.lang;
    toast(t('Die Sprache lässt sich nicht umstellen, weil der Browser keine Einstellungen speichert.'));
  }

  function restoreDraft() {
    try {
      const draft = sessionStorage.getItem(DRAFT_KEY);
      sessionStorage.removeItem(DRAFT_KEY);
      if (draft) $('prompt').value = draft;
    } catch (error) { /* ohne Speicher */ }
  }

  // ------------------------------------------------------------ Dateien

  function renderVideos(files) {
    const videos = files.filter((f) => f.type === 'video');
    const images = files.filter((f) => f.type === 'image').slice(0, MAX_THUMBS);
    const signature = files.map((f) => f.name + f.modified).join('|');
    // Auch eine leere Galerie muss einmal als "bekannt" gelten, sonst zählt das erste Video nie als neu.
    if (signature === state.videoSignature && state.knownVideos !== null) return;
    state.videoSignature = signature;

    const previous = state.knownVideos;
    state.knownVideos = new Set(videos.map((v) => v.name + v.modified));
    const container = $('videos');
    container.replaceChildren();
    if (!videos.length && !images.length) {
      const empty = document.createElement('p');
      empty.className = 'empty';
      empty.textContent = t('Noch keine Videos in diesem Gespräch. Starte links mit einem Auftrag.');
      container.append(empty);
      return;
    }
    videos.forEach((file) => {
      const isNew = previous !== null && !previous.has(file.name + file.modified);
      const card = document.createElement('div');
      card.className = 'media-card' + (isNew ? ' is-new' : '');
      card.innerHTML = `<video controls preload="metadata" src="${escapeHtml(mediaUrl(file))}"></video>
        <div class="media-meta"><strong>${escapeHtml(file.name)}</strong><span>${formatSize(file.size)} · ${formatTime(file.modified)}</span></div>`;
      const actions = document.createElement('div');
      actions.className = 'media-actions';
      const badge = document.createElement('span');
      badge.className = 'media-badge' + (isPreview(file) ? '' : ' is-final');
      badge.textContent = isPreview(file) ? t('Vorschau') : t('Final');
      actions.append(badge);
      if (isPreview(file)) {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'ghost small';
        button.textContent = t('Finale Version erstellen');
        button.title = t('Rendert dieses Video in voller Auflösung');
        button.addEventListener('click', () => requestFinal(file));
        actions.append(button);
      }
      card.append(actions);
      container.append(card);
      if (isNew) {
        toast(t('Neues Video: {0}', file.name));
        showSupportHintOnce();
      }
    });
    if (images.length) {
      const head = document.createElement('p');
      head.className = 'subhead';
      head.textContent = t('Vorschaubilder');
      const grid = document.createElement('div');
      grid.className = 'thumbs';
      images.forEach((file) => {
        const link = document.createElement('a');
        link.href = mediaUrl(file);
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.title = file.name;
        link.innerHTML = `<img loading="lazy" alt="${escapeHtml(file.name)}" src="${escapeHtml(mediaUrl(file))}">`;
        grid.append(link);
      });
      container.append(head, grid);
    }
  }

  function supportLink(href, text) {
    const link = document.createElement('a');
    link.className = 'support-link';
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = text;
    return link;
  }

  // Einmaliger Dank nach dem ersten Video, das live fertig wird. Ohne Browser-Speicher lieber gar nicht,
  // sonst käme der Hinweis bei jedem Video wieder.
  function showSupportHintOnce() {
    try {
      if (localStorage.getItem(SUPPORT_HINT_KEY)) return;
      localStorage.setItem(SUPPORT_HINT_KEY, '1');
    } catch (error) { return; }
    const note = document.createElement('div');
    note.className = 'support support-hint';
    const text = document.createElement('p');
    text.textContent = t('Dein Video ist fertig! Gefällt dir das Studio? Ein Stern auf GitHub hilft anderen, es zu finden – und über einen Kaffee freue ich mich sehr.');
    const links = document.createElement('div');
    links.className = 'support-links';
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'ghost small';
    close.textContent = t('Schließen');
    close.addEventListener('click', () => note.remove());
    links.append(supportLink(REPO_URL, t('⭐ Stern auf GitHub geben')), supportLink(COFFEE_URL, t('☕ Kaffee spendieren')), close);
    note.append(text, links);
    const messages = $('messages');
    messages.append(note);
    messages.scrollTop = messages.scrollHeight;
  }

  function renderAssets(files) {
    state.assets = files;
    const list = $('assets');
    list.replaceChildren(...files.map((file) => {
      const item = document.createElement('li');
      const name = document.createElement('span');
      const size = document.createElement('span');
      name.textContent = file.name;
      size.textContent = formatSize(file.size);
      item.append(name, size);
      return item;
    }));
  }

  async function refreshFiles() {
    // Nur die jüngste Anfrage zählt – sonst könnte nach "Neues Gespräch" die alte Galerie zurückkommen.
    const generation = state.filesGeneration = (state.filesGeneration || 0) + 1;
    try {
      const data = await api('/api/files', {}, FILES_TIMEOUT_MS);
      if (generation !== state.filesGeneration) return;
      renderVideos(data.exports || []);
      renderAssets(data.assets || []);
    } catch (error) { /* Nächster Versuch beim nächsten Intervall */ }
  }

  async function uploadFiles(fileList) {
    for (const file of fileList) {
      try {
        await api('/api/upload', {
          method: 'POST',
          headers: { 'X-Filename': encodeURIComponent(file.name), 'Content-Type': 'application/octet-stream' },
          body: file,
        });
        toast(t('Hochgeladen: {0} – du kannst die KI bitten, assets/{0} zu verwenden.', file.name));
      } catch (error) {
        toast(`${file.name}: ${error.message}`);
      }
    }
    refreshFiles();
  }

  // ------------------------------------------------------------ Anmeldung

  function showLogin(engine) {
    const info = ENGINES[engine] || ENGINES.claude;
    if (state.loginEngine !== engine) {
      clearInterval(state.loginTimer);
      $('login-status').textContent = '';
      $('login-link').hidden = true;
      $('login-code').hidden = true;
    }
    state.loginEngine = engine in ENGINES ? engine : 'claude';
    $('login-title').textContent = info.loginTitle;
    $('login-intro').textContent = info.loginIntro;
    $('login').hidden = false;
  }

  // Liefert den Anmeldestatus: 'ok', 'login' (Anmeldung nötig), 'missing' oder 'unknown'.
  async function checkLogin(force, engine = currentEngine()) {
    try {
      const status = await api(`/api/auth?engine=${engine}` + (force ? '&force=1' : ''));
      if (!status.installed) { toast(ENGINES[engine].missing); return 'missing'; }
      if (status.logged_in) { $('login').hidden = true; return 'ok'; }
      showLogin(engine);
      return 'login';
    } catch (error) { toast(error.message); }
    return 'unknown';
  }

  async function pollLogin() {
    const info = await api('/api/login').catch(() => null);
    if (!info || info.engine !== state.loginEngine) return;
    $('login-status').textContent = info.state === 'failed' ? t('Die Anmeldung hat nicht geklappt. Bitte erneut versuchen.') : t('Warte auf die Anmeldung im Browser …');
    if (info.url) { $('login-link').href = info.url; $('login-link').hidden = false; }
    $('login-code').hidden = !ENGINES[state.loginEngine].usesCode || !/code/i.test(info.output || '');
    if (info.state === 'running') return;
    clearInterval(state.loginTimer);
    if (info.state === 'done' && await checkLogin(true, state.loginEngine) === 'ok') toast(t('Angemeldet – los geht’s!'));
  }

  async function startLogin() {
    try {
      await postJson('/api/login', { engine: state.loginEngine });
      $('login-status').textContent = t('Anmeldung wird gestartet …');
      clearInterval(state.loginTimer);
      state.loginTimer = setInterval(pollLogin, LOGIN_POLL_MS);
    } catch (error) { toast(error.message); }
  }

  // ------------------------------------------------------------ Gespräche

  function conversationMeta(conversation) {
    const parts = [];
    if (conversation.updated) parts.push(formatTime(conversation.updated));
    parts.push(conversation.messages === 1 ? t('1 Auftrag') : t('{0} Aufträge', conversation.messages));
    if (conversation.engine) parts.push(conversation.engine === 'codex' ? 'ChatGPT' : 'Claude');
    if (conversation.current) parts.push(t('aktuelles Gespräch'));
    return parts.join(' · ');
  }

  function conversationEntry(conversation) {
    const item = document.createElement('li');
    const text = document.createElement('div');
    text.className = 'conversation-text';
    const title = document.createElement('strong');
    title.textContent = I18N.server(conversation.title);
    const meta = document.createElement('span');
    meta.className = 'conversation-meta';
    meta.textContent = conversationMeta(conversation);
    text.append(title, meta);
    if (conversation.snippet) {
      const snippet = document.createElement('span');
      snippet.className = 'conversation-snippet';
      snippet.textContent = conversation.snippet;
      text.append(snippet);
    }
    item.append(text);
    if (!conversation.current) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'primary small';
      button.textContent = t('Öffnen');
      button.addEventListener('click', () => openConversation(conversation.id));
      item.append(button);
    }
    return item;
  }

  function renderConversations(list) {
    if (list.length) {
      $('conversation-list').replaceChildren(...list.map(conversationEntry));
      return;
    }
    const empty = document.createElement('li');
    empty.className = 'empty';
    empty.textContent = $('conversation-search').value.trim() ? t('Keine passenden Gespräche gefunden.') : t('Noch keine Gespräche.');
    $('conversation-list').replaceChildren(empty);
  }

  async function searchConversations() {
    const query = $('conversation-search').value.trim();
    try {
      const data = await api('/api/conversations?q=' + encodeURIComponent(query));
      if (query === $('conversation-search').value.trim()) renderConversations(data.conversations);
    } catch (error) { toast(error.message); }
  }

  function showConversations() {
    $('conversations').hidden = false;
    $('conversation-search').focus();
    searchConversations();
  }

  async function openConversation(id) {
    if (state.busy) { toast(t('Es läuft gerade noch ein Auftrag.')); return; }
    try {
      await postJson('/api/conversations/open', { id });
      $('conversations').hidden = true;
      reloadConversation();
    } catch (error) {
      toast(error.message);
      searchConversations();
    }
  }

  // ------------------------------------------------------------ Sprecherstimme

  function showVoice(status) {
    state.voice = status;
    $('voice-service').value = state.voiceWantsGoogle ? 'google' : status.service;
    $('voice-language').value = status.language || '';
    $('voice-key-box').hidden = status.service !== 'google' && !state.voiceWantsGoogle;
    $('voice-key-remove').hidden = status.key_source !== 'studio';
    const texts = {
      studio: t('Ein Google-Schlüssel ist hinterlegt.'),
      system: t('Der Google-Schlüssel kommt aus den Einstellungen deines Computers (GEMINI_API_KEY).'),
    };
    $('voice-status').textContent = texts[status.key_source] || '';
  }

  async function loadVoice() {
    state.voiceWantsGoogle = false;
    try { showVoice(await api('/api/voice')); } catch (error) { /* Die Einstellung ist optional. */ }
  }

  async function saveVoice(changes, message) {
    try {
      state.voiceWantsGoogle = false;
      showVoice(await postJson('/api/voice', changes));
      $('voice-key').value = '';
      toast(message);
    } catch (error) {
      toast(error.message);
      if (state.voice) showVoice(state.voice);
    }
  }

  function chooseVoiceService() {
    const service = $('voice-service').value;
    // Google ohne Schlüssel: erst das Eingabefeld zeigen, gespeichert wird mit dem Schlüssel.
    // Das gilt auch, solange die Einstellung noch lädt und unbekannt ist, ob es einen Schlüssel gibt.
    if (service === 'google' && !(state.voice && state.voice.has_key)) {
      state.voiceWantsGoogle = true;
      $('voice-key-box').hidden = false;
      $('voice-key').focus();
      return;
    }
    saveVoice({ service }, t('Sprecherstimme gespeichert.'));
  }

  function saveVoiceKey() {
    const key = $('voice-key').value.trim();
    if (!key) { toast(t('Bitte den Google-Schlüssel einfügen.')); return; }
    saveVoice({ service: 'google', google_key: key }, t('Google-Schlüssel gespeichert.'));
  }

  // ------------------------------------------------------------ Updates

  function openUpdateDialog() {
    const info = state.update;
    if (!info) return;
    $('update-title').textContent = t('Update verfügbar');
    $('update-intro').textContent = t('Version {0} ist verfügbar. Installiert ist {1}.', info.latest,
      info.current ? t('Version {0}', info.current) : t('eine ältere Version'));
    $('update-changes').replaceChildren(...info.changes.map((change) => {
      const item = document.createElement('li');
      const versions = document.createElement('span');
      versions.textContent = change.from ? ` ${change.from} → ${change.to}` : t(' neu: {0}', change.to);
      item.append(change.name, versions);
      return item;
    }));
    $('update-note').hidden = false;
    $('update-start').hidden = false;
    $('update-start').disabled = state.busy;
    $('update-close').textContent = t('Später');
    $('update-status').textContent = state.busy ? t('Warte, bis der laufende Auftrag fertig ist.') : '';
    $('update').hidden = false;
  }

  function showUpdateFailure(result) {
    $('update-title').textContent = t('Update hat nicht geklappt');
    $('update-intro').textContent = t('{0} Das Studio läuft mit der bisherigen Version weiter. Du kannst es später erneut versuchen.',
      I18N.server(result.message) || t('Beim Update ist ein Fehler aufgetreten.'));
    $('update-changes').replaceChildren();
    $('update-note').hidden = true;
    $('update-start').hidden = true;
    $('update-close').textContent = t('Schließen');
    $('update-status').textContent = result.log ? t('Protokoll: {0}', result.log) : '';
    $('update').hidden = false;
  }

  async function checkUpdate(force) {
    try {
      const info = await api('/api/update' + (force ? '?force=1' : ''));
      state.update = info;
      $('info-version').textContent = info.current ? t('Version {0}', info.current) : '';
      $('update-open').hidden = !info.available;
      if (info.result) {
        if (info.result.ok) toast(t('Update installiert – du nutzt jetzt Version {0}.', info.result.version));
        else showUpdateFailure(info.result);
        postJson('/api/update/ack').catch(() => { /* wird beim nächsten Start erneut gemeldet */ });
      }
    } catch (error) { /* Die Update-Prüfung ist optional. */ }
  }

  async function startUpdate() {
    if (state.busy) { toast(t('Es läuft gerade noch ein Auftrag.')); return; }
    $('update-start').disabled = true;
    $('update-close').disabled = true;
    try {
      await postJson('/api/update/start');
      state.updating = true;
      $('update-status').textContent = t('Das Studio wird aktualisiert … Das kann einige Minuten dauern. Danach öffnet es sich in einem neuen Tab, und du kannst diesen hier schließen.');
      setTimeout(() => {
        $('update-status').textContent = t('Das Studio hat sich nicht wieder gemeldet. Starte es bitte über das Symbol „Motion Studio“. Es zeigt dann, ob das Update geklappt hat.');
        $('update-close').disabled = false;
        $('update-close').textContent = t('Schließen');
      }, UPDATE_GIVE_UP_MS);
    } catch (error) {
      $('update-status').textContent = error.message;
      $('update-start').disabled = false;
      $('update-close').disabled = false;
    }
  }

  // ------------------------------------------------------------ Start

  function setupControls() {
    I18N.applyToPage();
    $('lang').value = I18N.lang;
    $('lang').addEventListener('change', () => switchLanguage($('lang').value));
    restoreDraft();
    try { $('model').value = localStorage.getItem('studio-model') || DEFAULT_MODEL; } catch (e) { /* ohne Speicher */ }
    if (!$('model').value) $('model').value = DEFAULT_MODEL;
    $('model').addEventListener('change', async () => {
      if (await checkLogin(false) === 'missing') $('model').value = DEFAULT_MODEL;
      try { localStorage.setItem('studio-model', $('model').value); } catch (e) { /* ohne Speicher */ }
    });

    $('composer').addEventListener('submit', sendPrompt);
    $('prompt').addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) sendPrompt(event);
    });
    $('stop').addEventListener('click', () => postJson('/api/stop').catch((e) => toast(e.message)));
    $('new-project').addEventListener('click', async () => {
      if (state.busy) { toast(t('Es läuft gerade noch ein Auftrag.')); return; }
      if (!window.confirm(t('Neues Gespräch beginnen? Deine Videos und Dateien bleiben erhalten.'))) return;
      try {
        await postJson('/api/reset');
        reloadConversation();
      } catch (error) { toast(error.message); }
    });
    $('open-folder').addEventListener('click', () => postJson('/api/open', { target: 'studio' }).catch((e) => toast(e.message)));
    document.querySelectorAll('[data-open]').forEach((button) => {
      button.addEventListener('click', () => postJson('/api/open', { target: button.dataset.open }).catch((e) => toast(e.message)));
    });

    const dropzone = $('dropzone');
    $('file-input').addEventListener('change', (event) => { uploadFiles(event.target.files); event.target.value = ''; });
    ['dragenter', 'dragover'].forEach((type) => dropzone.addEventListener(type, (e) => { e.preventDefault(); dropzone.classList.add('is-over'); }));
    ['dragleave', 'drop'].forEach((type) => dropzone.addEventListener(type, () => dropzone.classList.remove('is-over')));
    dropzone.addEventListener('drop', (event) => { event.preventDefault(); uploadFiles(event.dataTransfer.files); });
    window.addEventListener('dragover', (event) => event.preventDefault());
    window.addEventListener('drop', (event) => event.preventDefault());

    const info = $('info');
    $('info-open').addEventListener('click', () => { info.hidden = false; $('info-close').focus(); loadVoice(); });
    $('voice-service').addEventListener('change', chooseVoiceService);
    $('voice-language').addEventListener('change', () => saveVoice(
      { language: $('voice-language').value }, t('Sprache der Sprecherstimme gespeichert.')));
    $('voice-key-save').addEventListener('click', saveVoiceKey);
    $('voice-key-remove').addEventListener('click', () => saveVoice(
      { service: 'edge', google_key: '' }, t('Google-Schlüssel entfernt. Die Sprecherstimme kommt jetzt von Microsoft.')));
    $('info-close').addEventListener('click', () => { info.hidden = true; });
    info.addEventListener('click', (event) => { if (event.target === info) info.hidden = true; });
    document.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape') return;
      info.hidden = true;
      $('conversations').hidden = true;
      if (!state.updating) $('update').hidden = true;
    });

    $('conversations-open').addEventListener('click', showConversations);
    $('conversations-close').addEventListener('click', () => { $('conversations').hidden = true; });
    $('conversations').addEventListener('click', (event) => {
      if (event.target === $('conversations')) $('conversations').hidden = true;
    });
    $('conversation-search').addEventListener('input', () => {
      clearTimeout(state.searchTimer);
      state.searchTimer = setTimeout(searchConversations, SEARCH_DELAY_MS);
    });
    $('update-open').addEventListener('click', openUpdateDialog);
    $('update-start').addEventListener('click', startUpdate);
    $('update-close').addEventListener('click', () => { $('update').hidden = true; });

    $('login-start').addEventListener('click', startLogin);
    $('login-check').addEventListener('click', async () => {
      if (await checkLogin(true, state.loginEngine) !== 'ok') $('login-status').textContent = t('Noch nicht angemeldet.');
    });
    $('login-code-send').addEventListener('click', () => {
      postJson('/api/login/code', { code: $('login-code-input').value }).catch((e) => toast(e.message));
      $('login-code-input').value = '';
    });
  }

  setupControls();
  window.CMGPresets.init({ api, postJson, toast, prompt: $('prompt'), getAssets: () => state.assets });
  checkLogin(false).then((result) => {
    if (result === 'missing' && currentEngine() !== 'claude') { $('model').value = DEFAULT_MODEL; checkLogin(false); }
  });
  refreshFiles();
  loadVoice();
  checkUpdate(false);
  setInterval(() => checkUpdate(false), UPDATE_CHECK_MS);
  setInterval(() => { if (state.busy) refreshFiles(); }, BUSY_FILES_MS);
  setInterval(updateWorkingText, 1000);
  pollLoop();
})();
