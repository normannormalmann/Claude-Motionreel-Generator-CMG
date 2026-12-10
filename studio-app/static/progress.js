// Fortschritt eines Auftrags: Phasenleiste über dem Eingabefeld und der Stand beim Rendern.
(() => {
  'use strict';

  const ORDER = ['plan', 'stimme', 'bauen', 'pruefen', 'rendern'];
  const { t } = window.CMGI18n;
  const $ = (id) => document.getElementById(id);
  let current = 0;
  let seen = new Set([ORDER[0]]);

  function draw() {
    document.querySelectorAll('#phases li').forEach((step) => {
      const index = ORDER.indexOf(step.dataset.phase);
      const active = index === current;
      step.classList.toggle('is-active', active);
      // Erledigt ist nur, was wirklich vorkam: Ein Video ohne Sprecher überspringt „Stimme“.
      step.classList.toggle('is-done', !active && seen.has(step.dataset.phase));
      if (active) step.setAttribute('aria-current', 'step'); else step.removeAttribute('aria-current');
    });
  }

  /** Ein neuer Auftrag beginnt wieder beim Planen. */
  function reset() {
    current = 0;
    seen = new Set([ORDER[0]]);
    draw();
  }

  /** Jeder Eintrag des Gesprächs kann die Phase weiterschalten (Arbeitsschritte tragen ihre Phase). */
  function note(item) {
    if (item.kind === 'user') { reset(); return; }
    const index = item.kind === 'tool' ? ORDER.indexOf(item.phase) : -1;
    if (index < 0) return;
    current = index;
    seen.add(item.phase);
    draw();
  }

  /** Stand von tools/rendern.py: {step, done, total} – oder null, wenn gerade nichts rendert. */
  function setRender(render) {
    const box = $('render-progress');
    box.hidden = !render;
    if (!render) return;
    $('render-bar').max = render.total;
    $('render-bar').value = render.done;
    $('render-text').textContent = render.step === 'kodieren'
      ? t('Alle Bilder fertig – das Video wird zusammengesetzt …')
      : t('{0} von {1} Bildern', render.done, render.total);
  }

  draw();
  window.CMGProgress = { reset, note, setRender };
})();
