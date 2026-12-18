// Vorschlagsbilder: Die KI zeichnet mit tools/vorschlaege.py mehrere Standbilder und beendet ihre Antwort mit
// der Zeile <<VORSCHLAEGE <Kennung>>>. Unter dieser Antwort stehen dann genau die Bilder dieses Satzes,
// jedes mit einem Knopf zur Wahl. Ältere Sätze oder die eines anderen Gesprächs passen nicht zur Kennung.
(() => {
  'use strict';

  const MARK = /<<VORSCHLAEGE(?:[ \t]+([\w-]+))?>>/g;
  // tools/vorschlaege.py legt die Bilder als exports/<Gespräch>/vorschlaege/<Kennung>/vorschlag_<Nummer>.png ab.
  const PICTURE = /^vorschlaege\/([\w-]+)\/vorschlag_([1-6])\.png$/;
  const { t } = window.CMGI18n;
  let options = { choose: () => {}, mediaUrl: (file) => file.url, isBusy: () => false };
  let proposals = [];

  const isProposal = (file) => file.name.startsWith('vorschlaege/');
  const strip = (text) => text.replace(MARK, '');

  /** Kennung des Satzes, den eine Antwort zur Wahl stellt: '' ohne Kennung, null ohne Kennzeichnung. */
  function setOf(text) {
    const marks = [...text.matchAll(MARK)];
    return marks.length ? (marks[marks.length - 1][1] || '') : null;
  }

  function remove() {
    document.querySelectorAll('.choice-actions').forEach((actions) => actions.remove());
  }

  function card(proposal) {
    const element = document.createElement('div');
    element.className = 'choice-card';
    const link = document.createElement('a');
    link.href = options.mediaUrl(proposal.file);
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.title = t('Groß ansehen');
    const image = document.createElement('img');
    image.loading = 'lazy';
    image.alt = t('Vorschlag {0}', proposal.number);
    image.src = options.mediaUrl(proposal.file);
    link.append(image);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'primary small';
    button.textContent = t('Vorschlag {0} nehmen', proposal.number);
    button.addEventListener('click', () => options.choose(proposal.number));
    element.append(link, button);
    return element;
  }

  function note(text) {
    const element = document.createElement('p');
    element.className = 'fine';
    element.textContent = text;
    return element;
  }

  function fill() {
    document.querySelectorAll('.choice-actions').forEach((actions) => {
      const grid = actions.querySelector('.choice-grid');
      const set = actions.dataset.set;
      const matching = set ? proposals.filter((proposal) => proposal.set === set) : [];
      if (matching.length) {
        grid.replaceChildren(...matching.map(card));
      } else if (set && options.isBusy()) {
        grid.replaceChildren(note(t('Die Bilder erscheinen gleich …')));
      } else {
        grid.replaceChildren(note(t('Keine Vorschlagsbilder gefunden. Schreibe unten, wie es weitergehen soll.')));
      }
    });
  }

  /** Bereich unter einer Antwort mit Vorschlägen; die Bilder kommen mit der nächsten Dateiliste dazu. */
  function actions(text) {
    const element = document.createElement('div');
    element.className = 'choice-actions';
    element.dataset.set = setOf(text) || '';
    const grid = document.createElement('div');
    grid.className = 'choice-grid';
    const hint = document.createElement('span');
    hint.textContent = t('Oder schreibe unten, was du an einem Vorschlag ändern möchtest.');
    element.append(grid, hint);
    setTimeout(fill);
    return element;
  }

  /** Neue Dateiliste des Gesprächs: alle Vorschlagsbilder merken und passend anzeigen. */
  function update(files) {
    proposals = files
      .map((file) => ({ file, match: PICTURE.exec(file.name) }))
      .filter((entry) => entry.match)
      .map((entry) => ({ file: entry.file, set: entry.match[1], number: Number(entry.match[2]) }))
      .sort((a, b) => a.number - b.number);
    fill();
  }

  function setup(next) {
    options = Object.assign({}, options, next);
  }

  window.CMGChoices = {
    has: (text) => setOf(text) !== null, strip, isProposal, actions, update, fill, remove, setup,
  };
})();
