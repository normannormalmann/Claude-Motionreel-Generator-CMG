// Marken und Projekte: Auswahl der Marke oben, Projektname über dem Eingabefeld.
// Jede Marke hat eigene Dateien, Gespräche und Projekte; „Allgemein“ ist der Studio-Ordner wie bisher.
(() => {
  'use strict';

  // Ein Doppelpunkt kommt in Markennamen nie vor – so kann keine Marke wie dieser Eintrag heißen.
  const NEW_BRAND = ':neu';
  const MAX_NAME = 40;
  const $ = (id) => document.getElementById(id);
  const { t } = window.CMGI18n;
  let options = { api: null, postJson: null, toast: () => {}, onSwitch: () => {}, isBusy: () => false };
  let current = null;
  let project = null;
  let loading = false;

  function fillBrands(data) {
    const select = $('brand');
    const general = new Option(t('Allgemein'), '');
    const brands = data.brands.map((name) => new Option(name, name));
    select.replaceChildren(general, ...brands, new Option(t('Neue Marke …'), NEW_BRAND));
    current = data.current || null;
    // Wurde der Ordner der Marke gelöscht, steht die Auswahl auf „Allgemein“ statt leer.
    select.value = current && data.brands.includes(current) ? current : '';
    $('project-list').replaceChildren(...data.projects.map((name) => new Option(name)));
    $('files-brand').textContent = current ? `– ${current}` : '';
  }

  async function load() {
    if (loading) return;
    loading = true;
    try {
      fillBrands(await options.api('/api/brands'));
    } catch (error) {
      /* Beim nächsten Stand vom Server erneut */
    } finally {
      loading = false;
    }
  }

  async function switchTo(body, path) {
    try {
      fillBrands(await options.postJson(path, body));
      $('project').value = '';
      options.onSwitch();
    } catch (error) {
      options.toast(error.message);
      $('brand').value = current || '';
    }
  }

  function onChange() {
    const value = $('brand').value;
    if (options.isBusy()) {
      options.toast(t('Es läuft gerade noch ein Auftrag.'));
      $('brand').value = current || '';
      return;
    }
    if (value !== NEW_BRAND) {
      switchTo({ name: value || null }, '/api/brand');
      return;
    }
    const name = (window.prompt(t('Name der neuen Marke (z. B. Firma oder Kunde):')) || '').trim();
    if (!name) {
      $('brand').value = current || '';
      return;
    }
    switchTo({ name: name.slice(0, MAX_NAME) }, '/api/brands/create');
  }

  /** Stand vom Server: Marke und Projekt des aktuellen Gesprächs (auch nach dem Öffnen eines alten). */
  function sync(brand, nextProject) {
    const next = nextProject || null;
    // Neue Marke oder neues Projekt: Auswahl und Projektvorschläge auffrischen.
    if ((brand || null) !== current || (next && next !== project)) load();
    project = next;
    $('project-field').hidden = Boolean(project);
    $('project-current').hidden = !project;
    $('project-current').textContent = project ? t('Projekt: {0}', project) : '';
  }

  /** Projektname für den ersten Auftrag eines Gesprächs – danach steht das Projekt fest. */
  function projectForNewChat() {
    return project ? '' : $('project').value.trim();
  }

  function init(next) {
    options = Object.assign({}, options, next);
    $('brand').addEventListener('change', onChange);
    load();
  }

  window.CMGBrands = { init, load, sync, projectForNewChat };
})();
