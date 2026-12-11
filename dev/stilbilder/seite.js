// Legt alle Stilbilder in der Reihenfolge von styles-data.js in ein Raster; erzeugen.py fotografiert es.
(() => {
  'use strict';
  const list = window.CMGStyleList;
  const { draw, width, height } = window.STIL_BILDER;
  const grid = document.getElementById('raster');
  grid.style.gridTemplateColumns = `repeat(${list.columns}, ${width}px)`;
  const missing = list.styles.filter((style) => !draw[style.id]).map((style) => style.id);
  list.styles.forEach((style, index) => {
    const holder = document.createElement('div');
    // Jedes Bild bekommt eigene Kennungen, damit sich Filter und Muster nicht in die Quere kommen.
    const svg = (draw[style.id] ? draw[style.id]() : '').replace(/id="([^"]+)"/g, `id="s${index}-$1"`).replace(/url\(#([^)]+)\)/g, `url(#s${index}-$1)`);
    holder.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">${svg}</svg>`;
    grid.append(holder.firstChild);
  });
  document.body.dataset.missing = missing.join(',');
  document.body.dataset.ready = '1';
})();
