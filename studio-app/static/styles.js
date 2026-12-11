// Stil-Auswahl: Stile mit Vorschaubild durchsuchen und per Klick in den Auftrag übernehmen.
// Die Liste steht in styles-data.js, die Bilder liegen in der Reihenfolge der Liste in styles.jpg.
(() => {
  'use strict';

  const { t, lang } = window.CMGI18n;
  const list = window.CMGStyleList;
  const $ = (id) => document.getElementById(id);
  // Die Zeile im Auftrag beginnt so – in beiden Sprachen erkennbar, damit ein neuer Stil den alten ersetzt.
  const LINE_START = /^\s*(Stil|Style):\s/;
  let tools = { prompt: null, toast: () => {} };
  let category = '';

  const localized = (entry) => entry[lang === 'en' ? 'en' : 'de'];
  const rows = Math.ceil(list.styles.length / list.columns);

  /** Die Zeile, die im Auftrag steht: „Stil: Aquarell – weich verlaufende Farbflächen …“. */
  function styleLine(style) {
    const texts = localized(style);
    return t('Stil: {0} – {1}', texts.name, texts.look);
  }

  function withoutStyle(text) {
    return text.split('\n').filter((line) => !LINE_START.test(line)).join('\n').trimEnd();
  }

  function chosenName() {
    const line = tools.prompt.value.split('\n').find((entry) => LINE_START.test(entry)) || '';
    return line.replace(LINE_START, '').split(' – ')[0].trim();
  }

  function apply(style) {
    const rest = withoutStyle(tools.prompt.value);
    tools.prompt.value = (rest ? rest + '\n' : '') + styleLine(style);
    tools.toast(t('Stil übernommen: {0}', localized(style).name));
    close();
    tools.prompt.focus();
    tools.prompt.setSelectionRange(tools.prompt.value.length, tools.prompt.value.length);
  }

  function clear() {
    tools.prompt.value = withoutStyle(tools.prompt.value);
    render();
  }

  function thumb(index) {
    const element = document.createElement('div');
    element.className = 'style-thumb';
    const column = index % list.columns;
    const row = Math.floor(index / list.columns);
    element.style.backgroundSize = `${list.columns * 100}% ${rows * 100}%`;
    element.style.backgroundPosition = `${list.columns > 1 ? (column / (list.columns - 1)) * 100 : 0}% ${rows > 1 ? (row / (rows - 1)) * 100 : 0}%`;
    return element;
  }

  function card(style, index, chosen) {
    const texts = localized(style);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'style-card' + (texts.name === chosen ? ' is-chosen' : '');
    button.title = texts.look;
    const name = document.createElement('strong');
    name.textContent = texts.name;
    const look = document.createElement('span');
    look.textContent = texts.look;
    button.append(thumb(index), name, look);
    button.addEventListener('click', () => apply(style));
    return button;
  }

  function matches(style, words) {
    const haystack = [style.de.name, style.de.look, style.en.name, style.en.look].join(' ').toLowerCase();
    return words.every((word) => haystack.includes(word));
  }

  function render() {
    const words = $('style-search').value.toLowerCase().split(/\s+/).filter(Boolean);
    const chosen = chosenName();
    const cards = list.styles
      .map((style, index) => ({ style, index }))
      .filter(({ style }) => (!category || style.cat === category) && matches(style, words))
      .map(({ style, index }) => card(style, index, chosen));
    $('style-grid').replaceChildren(...cards);
    $('style-empty').hidden = cards.length > 0;
    $('style-clear').hidden = !chosen;
    [...$('style-cats').children].forEach((button) => {
      const active = button.dataset.cat === category;
      button.classList.toggle('is-active', active);
      button.setAttribute('aria-pressed', String(active));
    });
  }

  function categoryButtons() {
    const all = [{ id: '', de: 'Alle', en: 'All' }].concat(list.categories);
    $('style-cats').replaceChildren(...all.map((entry) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'ghost small style-cat';
      button.dataset.cat = entry.id;
      button.textContent = localized({ de: entry.de, en: entry.en });
      button.addEventListener('click', () => { category = entry.id; render(); });
      return button;
    }));
  }

  function open() {
    $('style-search').value = '';
    category = '';
    render();
    $('style-picker').hidden = false;
    $('style-search').focus();
  }

  function close() {
    $('style-picker').hidden = true;
  }

  function init(given) {
    tools = given;
    categoryButtons();
    $('style-open').addEventListener('click', open);
    $('style-close').addEventListener('click', close);
    $('style-clear').addEventListener('click', clear);
    $('style-search').addEventListener('input', render);
    $('style-picker').addEventListener('click', (event) => { if (event.target === $('style-picker')) close(); });
    document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && !$('style-picker').hidden) close(); });
  }

  window.CMGStyles = { init };
})();
