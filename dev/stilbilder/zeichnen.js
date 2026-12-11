// Zeichnet die Vorschaubilder der Stil-Auswahl als SVG (240 × 135). Jedes Bild zeigt dasselbe Motiv
// – Sonne, Hügel, Figur – oder ein für den Stil typisches Motiv, komplett selbst gezeichnet.
// Aufruf über erzeugen.py; das Ergebnis ist studio-app/static/styles.jpg.
(() => {
  'use strict';

  const W = 240;
  const H = 135;
  const SANS = 'Arial, Helvetica, sans-serif';
  const SERIF = 'Georgia, "Times New Roman", serif';
  const MONO = '"Courier New", Consolas, monospace';
  const HAND = '"Segoe Print", "Comic Sans MS", "Bradley Hand", cursive';

  const rect = (x, y, w, h, fill, extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" ${extra}/>`;
  const circle = (cx, cy, r, fill, extra = '') => `<circle cx="${cx}" cy="${cy}" r="${r}" fill="${fill}" ${extra}/>`;
  const path = (d, fill, extra = '') => `<path d="${d}" fill="${fill}" ${extra}/>`;
  const line = (x1, y1, x2, y2, stroke, width = 1, extra = '') =>
    `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${width}" ${extra}/>`;
  const text = (x, y, value, size, fill, extra = '') =>
    `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-family='${SANS}' ${extra}>${value}</text>`;
  const group = (content, extra = '') => `<g ${extra}>${content}</g>`;
  const bg = (fill) => rect(0, 0, W, H, fill);

  // Fester Zufall: Die Bilder sehen bei jedem Erzeugen gleich aus.
  function random(seed) {
    let state = seed;
    return () => {
      state = (state * 1664525 + 1013904223) % 4294967296;
      return state / 4294967296;
    };
  }

  const HILL_BACK = 'M0 135 L0 96 Q60 62 122 98 T240 86 L240 135Z';
  const HILL_FRONT = 'M0 135 L0 114 Q80 92 150 115 T240 108 L240 135Z';

  /** Das gemeinsame Motiv: Himmel, Sonne, zwei Hügel, eine Figur. */
  function scene(p, stroke = '') {
    return bg(p.sky) + circle(182, 44, 22, p.sun, stroke) + path(HILL_BACK, p.back, stroke) + path(HILL_FRONT, p.front, stroke)
      + rect(52, 72, 26, 40, p.body, `rx="11" ${stroke}`) + circle(65, 59, 13, p.head, stroke);
  }

  const rough = (id, frequency, scale, seed = 3) => `<filter id="${id}" x="-10%" y="-10%" width="120%" height="120%">
    <feTurbulence type="fractalNoise" baseFrequency="${frequency}" numOctaves="2" seed="${seed}" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="${scale}"/></filter>`;
  const glow = (id, blur) => `<filter id="${id}" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="${blur}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`;
  const shadow = (id, dx, dy, blur, opacity) => `<filter id="${id}" x="-30%" y="-30%" width="160%" height="170%">
    <feDropShadow dx="${dx}" dy="${dy}" stdDeviation="${blur}" flood-color="#000" flood-opacity="${opacity}"/></filter>`;
  const dots = (id, size, radius, fill) => `<pattern id="${id}" width="${size}" height="${size}" patternUnits="userSpaceOnUse">
    ${circle(size / 2, size / 2, radius, fill)}</pattern>`;
  const paper = (id, opacity, seed = 8) => `<filter id="${id}"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="${seed}"/>
    <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 ${opacity} 0"/></filter>`;
  const grain = (id) => rect(0, 0, W, H, '#000', `filter="url(#${id})"`);

  function eyes(cx, cy, gap, r, fill = '#111') {
    return circle(cx - gap, cy, r, fill) + circle(cx + gap, cy, r, fill);
  }

  const DRAW = {
    flat: () => scene({ sky: '#FFE9C7', sun: '#FF8A3D', back: '#2EC4B6', front: '#1B998B', body: '#3D5A80', head: '#F4C9A0' })
      + path('M78 112 L140 135 L78 135Z', '#157F73', 'opacity="0.6"'),

    minimal: () => bg('#F7F5F0') + circle(150, 58, 24, '#E8551F') + line(40, 92, 200, 92, '#1b1a17', 1.2)
      + text(40, 62, 'Weniger.', 17, '#1b1a17', 'font-weight="300"') + rect(40, 100, 34, 2, '#1b1a17'),

    swiss: () => bg('#F1F1EF') + rect(0, 0, 84, H, '#E30613') + text(8, 92, 'Aa', 50, '#fff', 'font-weight="700"')
      + text(98, 38, 'Typo', 26, '#111', 'font-weight="700"') + text(98, 62, 'grafie', 26, '#111', 'font-weight="700"')
      + [78, 88, 98, 108].map((y, i) => rect(98, y, 120 - i * 18, 3, '#111')).join('') + line(98, 70, 226, 70, '#111', 1),

    bauhaus: () => bg('#F1E6CC') + circle(70, 62, 40, '#D62828') + rect(112, 30, 70, 70, '#1D4E89')
      + path('M150 118 L226 118 L188 52Z', '#F4B400') + rect(20, 108, 200, 7, '#111') + rect(196, 14, 7, 90, '#111'),

    memphis: () => `<defs>${dots('mp', 9, 1.6, '#111')}</defs>` + bg('#FFD6E0') + rect(0, 0, 90, 60, 'url(#mp)')
      + path('M130 22 L196 22 L163 78Z', '#2EC4B6', 'stroke="#111" stroke-width="3"') + circle(70, 88, 26, '#FFD23F', 'stroke="#111" stroke-width="3"')
      + path('M110 110 q10 -16 20 0 t20 0 t20 0 t20 0 t20 0', 'none', 'stroke="#7B2CBF" stroke-width="5" stroke-linecap="round"')
      + rect(196, 70, 30, 30, '#FF5D8F', 'stroke="#111" stroke-width="3" transform="rotate(18 211 85)"')
      + path('M20 70 l8 -10 l8 10 l8 -10 l8 10', 'none', 'stroke="#111" stroke-width="3"'),

    brutalist: () => bg('#FFFFFF') + rect(22, 24, 120, 76, '#111') + rect(16, 18, 120, 76, '#FFE600', 'stroke="#111" stroke-width="4"')
      + `<text x="28" y="70" font-size="40" font-weight="700" fill="#111" font-family='${MONO}'>RAW</text>`
      + rect(156, 18, 66, 30, '#fff', 'stroke="#111" stroke-width="4"') + rect(156, 60, 66, 54, '#111')
      + `<text x="162" y="38" font-size="12" fill="#111" font-family='${MONO}'>[ 01 ]</text>` + line(16, 116, 142, 116, '#111', 4),

    gradient: () => `<defs><linearGradient id="gr" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6A3DE8"/>
      <stop offset="0.55" stop-color="#F0478C"/><stop offset="1" stop-color="#FFB347"/></linearGradient><filter id="grb"><feGaussianBlur stdDeviation="14"/></filter></defs>`
      + bg('url(#gr)') + circle(60, 30, 44, '#8EC5FF', 'opacity="0.55" filter="url(#grb)"') + circle(200, 120, 50, '#FFE066', 'opacity="0.6" filter="url(#grb)"')
      + text(24, 78, 'Fließend', 30, '#fff', 'font-weight="700"') + rect(24, 90, 70, 4, '#fff', 'rx="2" opacity="0.9"'),

    glass: () => `<defs><linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3A7BD5"/><stop offset="1" stop-color="#9D50BB"/></linearGradient></defs>`
      + bg('url(#gl)') + circle(60, 44, 34, '#FFB86B') + circle(196, 104, 40, '#5EEAD4')
      + rect(42, 34, 156, 72, '#fff', 'rx="14" fill-opacity="0.24" stroke="#fff" stroke-opacity="0.7" stroke-width="1.5"')
      + rect(58, 52, 70, 7, '#fff', 'rx="3.5" opacity="0.95"') + rect(58, 68, 120, 5, '#fff', 'rx="2.5" opacity="0.6"') + rect(58, 80, 96, 5, '#fff', 'rx="2.5" opacity="0.6"'),

    neon: () => `<defs>${glow('ng', 2.2)}<linearGradient id="ns" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE14D"/><stop offset="1" stop-color="#FF2E97"/></linearGradient></defs>`
      + bg('#0B0221') + circle(120, 70, 36, 'url(#ns)') + [62, 72, 82, 92].map((y, i) => rect(80, y, 80, 3 + i, '#0B0221')).join('') + rect(0, 86, W, 49, '#0B0221')
      + group([-160, -90, -40, 0, 40, 90, 160].map((dx) => line(120 + dx * 0.25, 86, 120 + dx * 1.6, 135, '#FF2E97', 1.2)).join('')
        + [86, 94, 106, 122].map((y) => line(0, y, W, y, '#22D3EE', 1.2)).join(''), 'filter="url(#ng)"'),

    duotone: () => scene({ sky: '#1D1B4B', sun: '#FF5A5F', back: '#3A3780', front: '#FF5A5F', body: '#FF9A9E', head: '#FFD0D1' })
      + circle(182, 44, 30, 'none', 'stroke="#FF5A5F" stroke-width="2" opacity="0.5"'),

    comic: () => `<defs>${dots('cd', 6, 1.5, '#D62828')}</defs>`
      + scene({ sky: '#4CC9F0', sun: '#FFD60A', back: '#52B788', front: '#2D6A4F', body: '#E63946', head: '#FFD7BA' }, 'stroke="#111" stroke-width="3.5" stroke-linejoin="round"')
      + rect(0, 0, W, 70, 'url(#cd)', 'opacity="0.35"')
      + path('M118 14 l10 12 l14 -8 l-2 16 l16 2 l-12 10 l10 12 l-16 0 l-2 16 l-12 -11 l-12 11 l-2 -16 l-16 0 l10 -12 l-12 -10 l16 -2 l-2 -16 l14 8Z', '#FFD60A', 'stroke="#111" stroke-width="3" transform="translate(-22 -4)"')
      + text(84, 49, 'POW!', 15, '#D62828', 'font-weight="900" font-style="italic"'),

    manga: () => `<defs>${dots('md', 5, 1.1, '#111')}</defs>` + bg('#fff')
      + group(Array.from({ length: 26 }, (_, i) => { const a = (i / 26) * Math.PI * 2; return line(120 + Math.cos(a) * 46, 62 + Math.sin(a) * 34, 120 + Math.cos(a) * 190, 62 + Math.sin(a) * 150, '#111', i % 3 ? 1 : 2.4); }).join(''))
      + path('M84 135 Q84 92 120 92 Q156 92 156 135Z', 'url(#md)', 'stroke="#111" stroke-width="2.5"') + circle(120, 62, 30, '#fff', 'stroke="#111" stroke-width="2.5"')
      + path('M88 58 Q96 22 126 30 Q150 26 152 60 Q140 44 128 48 Q112 40 88 58Z', '#111')
      + `<ellipse cx="109" cy="68" rx="6" ry="9" fill="#111"/><ellipse cx="131" cy="68" rx="6" ry="9" fill="#111"/>` + circle(111, 64, 2.4, '#fff') + circle(133, 64, 2.4, '#fff')
      + path('M114 82 q6 4 12 0', 'none', 'stroke="#111" stroke-width="1.8" stroke-linecap="round"'),

    ligne: () => scene({ sky: '#CFE8F3', sun: '#F6D365', back: '#9CC59B', front: '#6FA36E', body: '#C8553D', head: '#F2CDA8' }, 'stroke="#222" stroke-width="1.6"')
      + rect(150, 74, 34, 26, '#F4EBD9', 'stroke="#222" stroke-width="1.6"') + path('M146 76 L167 58 L188 76Z', '#B5523B', 'stroke="#222" stroke-width="1.6"')
      + rect(162, 84, 9, 16, '#7A5C3E', 'stroke="#222" stroke-width="1.6"') + path('M20 30 q10 -8 20 0 q10 -8 20 0 q-4 8 -20 6 q-16 2 -20 -6Z', '#fff', 'stroke="#222" stroke-width="1.6"'),

    cartoon: () => scene({ sky: '#7BDFF2', sun: '#FFD23F', back: '#7AE582', front: '#25A18E', body: '#FF6392', head: '#FFE0B5' }, 'stroke="#222" stroke-width="4" stroke-linejoin="round"')
      + eyes(182, 40, 7, 2.6) + path('M172 50 q10 9 20 0', 'none', 'stroke="#222" stroke-width="2.6" stroke-linecap="round"')
      + eyes(65, 57, 5, 2.4) + path('M59 64 q6 6 12 0', 'none', 'stroke="#222" stroke-width="2.4" stroke-linecap="round"'),

    noir: () => bg('#0D0D0D') + path('M0 135 L0 86 L26 86 L26 60 L58 60 L58 94 L84 94 L84 40 L118 40 L118 78 L150 78 L150 56 L186 56 L186 90 L214 90 L214 68 L240 68 L240 135Z', '#1E1E1E')
      + group([10, 28, 46, 64, 82, 100, 118].map((y) => path(`M40 ${y} L240 ${y + 30} L240 ${y + 40} L40 ${y + 10}Z`, '#F2F2F2')).join(''), 'opacity="0.2"')
      + path('M96 135 L96 84 Q96 70 110 70 L118 70 Q132 70 132 84 L132 135Z', '#000') + circle(114, 56, 12, '#000') + path('M96 50 L132 50 L128 44 L100 44Z', '#000')
      + circle(200, 30, 12, '#C1121F'),

    watercolor: () => `<defs>${rough('wr', 0.035, 14)}<filter id="wb"><feGaussianBlur stdDeviation="1.6"/></filter>${paper('wp', 0.12)}</defs>` + bg('#FBF7EF')
      + group(circle(182, 44, 24, '#F4A261', 'opacity="0.8"') + path(HILL_BACK, '#8EC5C1', 'opacity="0.75"') + path(HILL_FRONT, '#5B9A8B', 'opacity="0.7"')
        + rect(52, 72, 26, 40, '#C9728A', 'rx="11" opacity="0.8"') + circle(65, 59, 13, '#F1C9A5', 'opacity="0.9"') + circle(60, 26, 26, '#A9C9E8', 'opacity="0.5"'),
      'filter="url(#wr)"') + group(circle(182, 44, 14, '#E76F51', 'opacity="0.35"') + path(HILL_FRONT, '#2A6F6B', 'opacity="0.25"'), 'filter="url(#wb)"') + grain('wp'),

    retro: () => `<defs>${dots('rd', 4, 1.1, '#3B2F2F')}${paper('rp', 0.16)}</defs>` + bg('#E8D8B0')
      + group(Array.from({ length: 12 }, (_, i) => { const a = (i / 12) * Math.PI * 2; return path(`M182 44 L${182 + Math.cos(a) * 260} ${44 + Math.sin(a) * 260} L${182 + Math.cos(a + 0.26) * 260} ${44 + Math.sin(a + 0.26) * 260}Z`, '#F28F3B'); }).join(''), 'opacity="0.45"')
      + circle(182, 44, 22, '#C8553D') + path(HILL_BACK, '#588B8B') + path(HILL_FRONT, '#3B5B5B') + rect(52, 72, 26, 40, '#C8553D', 'rx="11"') + circle(65, 59, 13, '#F2D0A9')
      + rect(0, 0, W, H, 'url(#rd)', 'opacity="0.22"') + grain('rp'),

    chibi: () => bg('#FFE5EC') + circle(40, 30, 5, '#fff') + circle(206, 96, 7, '#fff') + path('M196 26 l3 7 l7 3 l-7 3 l-3 7 l-3 -7 l-7 -3 l7 -3Z', '#FFD166')
      + path('M30 96 c-6 -8 6 -14 8 -5 c2 -9 14 -3 8 5 l-8 9Z', '#FF8FAB') + rect(104, 92, 32, 28, '#B8C0FF', 'rx="12" stroke="#5E548E" stroke-width="2"')
      + circle(120, 62, 36, '#FFE0C2', 'stroke="#5E548E" stroke-width="2"') + path('M84 58 Q90 22 122 24 Q154 24 156 60 Q140 40 120 44 Q100 40 84 58Z', '#9D4EDD')
      + `<ellipse cx="106" cy="68" rx="7" ry="10" fill="#3C2A4D"/><ellipse cx="134" cy="68" rx="7" ry="10" fill="#3C2A4D"/>` + circle(108, 64, 3, '#fff') + circle(136, 64, 3, '#fff')
      + circle(96, 80, 5, '#FF8FAB', 'opacity="0.7"') + circle(144, 80, 5, '#FF8FAB', 'opacity="0.7"') + path('M115 82 q5 5 10 0', 'none', 'stroke="#3C2A4D" stroke-width="1.8" stroke-linecap="round"'),

    pixel: () => {
      const size = 7.5;
      const colors = { s: '#5BC0EB', y: '#FDE74C', w: '#FFFFFF', g: '#9BC53D', d: '#5A8F29', b: '#7B4B2A', r: '#E55934', h: '#F7C59F', k: '#1B1B1B' };
      const rows = [
        'ssssssssssssssssssssssssssssssss', 'ssssssssssssssssssssssyyyyssssss', 'ssswwwsssssssssssssssyyyyyysssss', 'sswwwwwssssssssssssssyyyyyysssss',
        'ssssssssssssssssswwwssyyyyssssss', 'sssssssssssssssswwwwwsssssssssss', 'ssssssssssssssssssssssssssssssss', 'sssssssshhhsssssssssssssssssssss',
        'sssssssshkhsssssssssssssdddsssss', 'sssssssshhhssssssssssssdddddssss', 'sssssssrrrrrssssssssssdddddddsss', 'sssssssrrrrrsssssssssssssbssssss',
        'ssssssssrrrssssssssssssssbssssss', 'gggggggggkgkgggggggggggggggggggg', 'gdggggdgggggggdgggggdggggggdgggg', 'dddddddddddddddddddddddddddddddd',
        'bbdbbbbbbdbbbbbbbdbbbbbbbbdbbbbb', 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',
      ];
      return group(rows.map((row, y) => [...row].map((key, x) => rect(x * size, y * size, size + 0.3, size + 0.3, colors[key])).join('')).join(''), 'shape-rendering="crispEdges"');
    },

    linocut: () => `<defs>${rough('lr', 0.09, 5)}</defs>` + bg('#F2E8CF')
      + group(circle(182, 44, 24, '#C1121F') + path(HILL_BACK, '#111') + path(HILL_FRONT, '#C1121F') + rect(52, 72, 26, 40, '#111', 'rx="6"') + circle(65, 59, 13, '#111')
        + [0, 1, 2, 3, 4, 5].map((i) => path(`M${18 + i * 38} 134 q14 -22 30 -26`, 'none', 'stroke="#F2E8CF" stroke-width="2.2"')).join('')
        + [0, 1, 2, 3, 4, 5, 6, 7].map((i) => { const a = (i / 8) * Math.PI * 2; return line(182 + Math.cos(a) * 29, 44 + Math.sin(a) * 29, 182 + Math.cos(a) * 40, 44 + Math.sin(a) * 40, '#111', 3.5); }).join(''),
      'filter="url(#lr)"'),

    crayon: () => `<defs>${rough('cr', 0.06, 6, 5)}<filter id="ct"><feTurbulence type="fractalNoise" baseFrequency="0.7 0.12" numOctaves="2" seed="4"/>
      <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -1.6 0.9"/><feComposite in2="SourceGraphic" operator="in"/></filter></defs>` + bg('#FFFDF5')
      + group(scene({ sky: '#BFE6FF', sun: '#FFC800', back: '#63C132', front: '#2E933C', body: '#E4572E', head: '#FFD3A8' }, 'stroke="#3A2E39" stroke-width="2.6" stroke-linejoin="round"'), 'filter="url(#cr)"')
      + rect(0, 0, W, H, '#fff', 'filter="url(#ct)" opacity="0.5"'),

    ink: () => `<defs>${rough('ir', 0.05, 3)}<filter id="ib"><feGaussianBlur stdDeviation="3"/></filter></defs>` + bg('#FDFCF8')
      + group(circle(182, 44, 26, '#9DBBE8') + path(HILL_FRONT, '#BCD2F0') + circle(66, 86, 26, '#C9DAF3'), 'filter="url(#ib)" opacity="0.8"')
      + group(circle(182, 44, 22, 'none') + path(HILL_BACK, 'none') + path(HILL_FRONT, 'none') + rect(52, 72, 26, 40, 'none', 'rx="11"') + circle(65, 59, 13, 'none')
        + path('M168 36 q6 -6 12 0 M176 50 q8 4 14 -2', 'none') + path('M10 128 l12 -10 M30 130 l14 -12 M120 128 l12 -9 M200 126 l12 -9', 'none'),
      'stroke="#1F4E9C" stroke-width="1.7" stroke-linecap="round" filter="url(#ir)"'),

    threed: () => `<defs><radialGradient id="t1" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="#FFE3B0"/><stop offset="1" stop-color="#F28C28"/></radialGradient>
      <radialGradient id="t2" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="#B9D7FF"/><stop offset="1" stop-color="#3A6FE0"/></radialGradient>
      <linearGradient id="t3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EAF0FF"/><stop offset="1" stop-color="#C9D4F2"/></linearGradient>
      <linearGradient id="t4" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8EE3C8"/><stop offset="1" stop-color="#2BA88A"/></linearGradient><filter id="tb"><feGaussianBlur stdDeviation="4"/></filter></defs>`
      + bg('url(#t3)') + `<ellipse cx="78" cy="112" rx="36" ry="7" fill="#1B2A5B" opacity="0.25" filter="url(#tb)"/><ellipse cx="170" cy="112" rx="40" ry="7" fill="#1B2A5B" opacity="0.25" filter="url(#tb)"/>`
      + circle(78, 74, 34, 'url(#t1)') + rect(138, 50, 62, 58, 'url(#t4)', 'rx="14"') + circle(212, 40, 14, 'url(#t2)') + `<ellipse cx="66" cy="60" rx="10" ry="6" fill="#fff" opacity="0.55"/>`,

    clay: () => `<defs>${rough('kr', 0.045, 7, 9)}<radialGradient id="k1" cx="0.4" cy="0.3" r="0.9"><stop offset="0" stop-color="#FFB38A"/><stop offset="1" stop-color="#D9622B"/></radialGradient>
      <radialGradient id="k2" cx="0.4" cy="0.3" r="0.9"><stop offset="0" stop-color="#9FD8A0"/><stop offset="1" stop-color="#4E9F5B"/></radialGradient>
      <radialGradient id="k3" cx="0.4" cy="0.3" r="0.9"><stop offset="0" stop-color="#FFE7A6"/><stop offset="1" stop-color="#E6B33D"/></radialGradient>${shadow('ks', 2, 4, 3, 0.3)}${paper('kp', 0.1, 2)}</defs>`
      + bg('#EADFCB') + group(path('M0 135 L0 104 Q70 84 130 104 T240 98 L240 135Z', 'url(#k2)') + circle(182, 44, 22, 'url(#k3)')
        + rect(96, 62, 46, 52, 'url(#k1)', 'rx="22"') + circle(119, 48, 20, 'url(#k1)'), 'filter="url(#kr)"')
      + eyes(119, 46, 7, 3) + path('M111 56 q8 6 16 0', 'none', 'stroke="#111" stroke-width="2.4" stroke-linecap="round"') + grain('kp'),

    cutout: () => `<defs>${shadow('ps', 0, 3, 2.5, 0.35)}${paper('pp', 0.08, 5)}</defs>` + bg('#F4E3C1')
      + group(circle(182, 44, 24, '#F2A65A'), 'filter="url(#ps)"') + group(path('M0 135 L0 84 Q60 54 122 88 T240 76 L240 135Z', '#7FB7A3'), 'filter="url(#ps)"')
      + group(path(HILL_BACK, '#4F8F7B'), 'filter="url(#ps)"') + group(path(HILL_FRONT, '#2F5D50'), 'filter="url(#ps)"')
      + group(rect(52, 72, 26, 40, '#D1495B', 'rx="4"') + circle(65, 59, 13, '#F6D5B5'), 'filter="url(#ps)"') + grain('pp'),

    lowpoly: () => {
      const next = random(11);
      const shades = ['#2A9D8F', '#3BB5A4', '#238276', '#52C7B4', '#1C6E64'];
      const sky = ['#264653', '#2C5364', '#31607A', '#22404D'];
      let out = bg('#264653');
      for (let x = 0; x < W; x += 40) for (let y = 0; y < 70; y += 35) {
        out += path(`M${x} ${y} L${x + 40} ${y} L${x} ${y + 35}Z`, sky[Math.floor(next() * 4)]) + path(`M${x + 40} ${y} L${x + 40} ${y + 35} L${x} ${y + 35}Z`, sky[Math.floor(next() * 4)]);
      }
      const peaks = [[0, 135, 50, 58, 96, 135], [60, 135, 122, 36, 186, 135], [140, 135, 196, 70, 240, 135]];
      peaks.forEach(([x1, y1, px, py, x2, y2]) => {
        const mid = (x1 + x2) / 2;
        out += path(`M${x1} ${y1} L${px} ${py} L${mid} ${y1}Z`, shades[Math.floor(next() * 5)]) + path(`M${mid} ${y1} L${px} ${py} L${x2} ${y2}Z`, shades[Math.floor(next() * 5)])
          + path(`M${px} ${py} L${px - 12} ${py + 22} L${px + 4} ${py + 16} L${px + 14} ${py + 24}Z`, '#E9F5F2');
      });
      return out + path('M182 20 L196 28 L196 44 L182 52 L168 44 L168 28Z', '#E9C46A') + path('M182 20 L196 28 L182 36 L168 28Z', '#F4D98B');
    },

    isometric: () => {
      const cube = (x, y, s, h, top, left, right) => path(`M${x} ${y} L${x + s} ${y - s / 2} L${x + 2 * s} ${y} L${x + s} ${y + s / 2}Z`, top)
        + path(`M${x} ${y} L${x + s} ${y + s / 2} L${x + s} ${y + s / 2 + h} L${x} ${y + h}Z`, left) + path(`M${x + 2 * s} ${y} L${x + s} ${y + s / 2} L${x + s} ${y + s / 2 + h} L${x + 2 * s} ${y + h}Z`, right);
      let grid = '';
      for (let i = -4; i < 12; i += 1) grid += line(i * 28, 135, i * 28 + 270, 0, '#D5DBE8', 0.8) + line(i * 28, 0, i * 28 + 270, 135, '#D5DBE8', 0.8);
      return bg('#EEF2F8') + grid + cube(40, 78, 30, 26, '#8FB8FF', '#4F7FDB', '#3563B8') + cube(100, 62, 30, 46, '#FFD27A', '#F0A93A', '#D0851F')
        + cube(160, 82, 26, 18, '#9BE3C2', '#4DBB90', '#2F9A72') + cube(112, 28, 18, 16, '#FF9AA8', '#E8607A', '#C4425E');
    },

    lineart: () => bg('#FFF9F0') + circle(182, 44, 22, '#FFB703')
      + group(circle(182, 44, 22, 'none') + path('M0 98 Q60 62 122 98 T240 86', 'none') + path('M0 114 Q80 92 150 115 T240 108', 'none')
        + rect(52, 72, 26, 40, 'none', 'rx="11"') + circle(65, 59, 13, 'none') + path('M20 34 q8 -10 18 -2 q10 -8 18 2 q8 0 8 8 l-52 0 q-2 -8 8 -8', 'none'),
      'stroke="#22223B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'),

    kinetic: () => bg('#111111') + text(14, 50, 'MACH', 44, '#fff', 'font-weight="900"') + text(162, 50, 'es', 30, '#FF6A33', 'font-weight="300" font-style="italic"')
      + text(14, 100, 'GROSS', 54, '#FF6A33', 'font-weight="900"') + text(204, 124, 'jetzt', 14, '#fff', 'font-weight="700" transform="rotate(-90 204 124)"') + rect(14, 110, 120, 5, '#fff'),

    collage: () => `<defs>${rough('or', 0.08, 5, 6)}${dots('od', 4, 1.3, '#111')}${shadow('os', 1, 2, 1.5, 0.35)}${paper('op', 0.12, 3)}</defs>` + bg('#E7DFD0')
      + group(rect(16, 20, 96, 74, '#2D6A9F', 'transform="rotate(-6 64 57)"'), 'filter="url(#or)"') + group(rect(108, 36, 110, 80, '#F2C14E', 'transform="rotate(4 163 76)"'), 'filter="url(#or)"')
      + group(circle(92, 70, 32, '#fff') + circle(92, 70, 32, 'url(#od)'), 'filter="url(#os)"') + rect(60, 14, 44, 13, '#F5E6A8', 'opacity="0.85" transform="rotate(-12 82 20)"')
      + group(rect(140, 58, 22, 28, '#111') + rect(166, 54, 22, 30, '#D1495B') + rect(192, 60, 20, 26, '#fff'), 'filter="url(#os)"')
      + `<text x="144" y="80" font-size="22" font-weight="700" fill="#fff" font-family='${SERIF}'>A</text><text x="170" y="78" font-size="22" font-weight="700" fill="#fff" font-family='${SANS}'>r</text><text x="196" y="80" font-size="20" fill="#111" font-family='${MONO}'>t</text>` + grain('op'),

    hud: () => `<defs>${glow('hg', 1.4)}</defs>` + bg('#050B14')
      + group(Array.from({ length: 13 }, (_, i) => line(i * 20, 0, i * 20, H, '#0E2A3D', 0.6)).join('') + Array.from({ length: 8 }, (_, i) => line(0, i * 20, W, i * 20, '#0E2A3D', 0.6)).join(''))
      + group(circle(88, 68, 38, 'none', 'stroke-width="1.2"') + circle(88, 68, 28, 'none', 'stroke-width="3" stroke-dasharray="44 12"') + circle(88, 68, 14, 'none', 'stroke-width="1"')
        + line(88, 20, 88, 116, '#22D3EE', 0.6) + line(40, 68, 136, 68, '#22D3EE', 0.6) + path('M150 96 l14 -18 l12 8 l16 -30 l14 16 l16 -24', 'none', 'stroke-width="1.6"')
        + rect(150, 22, 74, 26, 'none', 'stroke-width="1"'), 'stroke="#22D3EE" filter="url(#hg)"')
      + `<text x="156" y="40" font-size="13" fill="#22D3EE" font-family='${MONO}'>87.4 %</text><text x="150" y="116" font-size="8" fill="#5EEAD4" font-family='${MONO}'>SYS OK · 04:12</text>` + circle(88, 68, 3, '#F97316'),

    whiteboard: () => bg('#FFFFFF') + group(path('M52 62 a20 20 0 1 1 28 18 l0 10 l-16 0 l0 -10 a20 20 0 0 1 -12 -18Z', 'none') + path('M64 96 l16 0 M66 102 l12 0', 'none')
        + path('M100 70 l34 0 m-8 -7 l8 7 l-8 7', 'none') + rect(146, 48, 52, 44, 'none', 'rx="4"') + path('M154 82 l10 -14 l9 8 l14 -20', 'none')
        + path('M72 30 l0 -8 M44 42 l-7 -5 M100 42 l7 -5', 'none'), 'stroke="#111" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"')
      + path('M186 62 l-9 8', 'none', 'stroke="#E8551F" stroke-width="3" stroke-linecap="round"') + text(40, 122, 'Idee → Plan', 11, '#111', `font-family='${HAND}'`)
      + path('M196 92 l26 30 l-8 7 l-26 -30Z', '#2D6A9F') + path('M188 99 l8 -7 l-11 -4Z', '#111'),

    chalkboard: () => `<defs>${rough('br', 0.5, 2.2)}${paper('bp', 0.14, 4)}</defs>` + bg('#23473A') + rect(4, 4, 232, 127, 'none', 'stroke="#8B5E34" stroke-width="7"') + grain('bp')
      + group(circle(182, 46, 20, 'none', 'stroke="#FFE08A"') + path('M24 104 Q70 76 122 104 T220 96', 'none', 'stroke="#A8E6A1"') + path('M40 60 l36 0 m-8 -7 l8 7 l-8 7', 'none', 'stroke="#fff"')
        + path('M96 44 l30 0 l0 30 l-30 0Z', 'none', 'stroke="#FFB3C1"') + path('M158 22 l-6 -8 M206 22 l6 -8 M182 16 l0 -7', 'none', 'stroke="#FFE08A"'),
      'stroke-width="2.6" stroke-linecap="round" filter="url(#br)"')
      + `<text x="22" y="38" font-size="15" fill="#fff" font-family='${HAND}' filter="url(#br)">a² + b² = c²</text>`,

    blueprint: () => bg('#1B4F9C')
      + group(Array.from({ length: 25 }, (_, i) => line(i * 10, 0, i * 10, H, '#fff', i % 5 ? 0.25 : 0.6)).join('') + Array.from({ length: 14 }, (_, i) => line(0, i * 10, W, i * 10, '#fff', i % 5 ? 0.25 : 0.6)).join(''), 'opacity="0.5"')
      + group(circle(90, 68, 34, 'none') + circle(90, 68, 12, 'none') + Array.from({ length: 8 }, (_, i) => { const a = (i / 8) * Math.PI * 2; return `<rect x="84" y="24" width="12" height="12" fill="none" transform="rotate(${(a * 180) / Math.PI} 90 68)"/>`; }).join('')
        + rect(150, 46, 60, 44, 'none') + line(150, 100, 210, 100, '#fff', 1) + line(150, 96, 150, 104, '#fff', 1) + line(210, 96, 210, 104, '#fff', 1) + line(90, 68, 124, 34, '#fff', 0.8, 'stroke-dasharray="3 3"'),
      'stroke="#fff" stroke-width="1.3"')
      + `<text x="168" y="114" font-size="9" fill="#fff" font-family='${MONO}'>60 mm</text><text x="128" y="32" font-size="9" fill="#fff" font-family='${MONO}'>R 34</text>`,

    infographic: () => bg('#F6F8FB') + [[24, 96, 30, '#CBD5E1'], [50, 78, 48, '#94A3B8'], [76, 60, 66, '#0EA5E9'], [102, 44, 82, '#0369A1']].map(([x, y, h, fill]) => rect(x, y, 18, h, fill, 'rx="3"')).join('')
      + line(18, 127, 128, 127, '#334155', 1.5) + circle(184, 58, 30, 'none', 'stroke="#E2E8F0" stroke-width="12"')
      + circle(184, 58, 30, 'none', 'stroke="#F97316" stroke-width="12" stroke-dasharray="141 189" transform="rotate(-90 184 58)"')
      + text(184, 64, '75%', 15, '#0F172A', 'font-weight="700" text-anchor="middle"') + rect(152, 104, 64, 5, '#94A3B8', 'rx="2.5"') + rect(152, 114, 44, 5, '#CBD5E1', 'rx="2.5"')
      + text(24, 30, 'Wachstum', 14, '#0F172A', 'font-weight="700"'),

    doodle: () => `<defs>${rough('dr', 0.06, 2.4, 7)}</defs>` + bg('#FFFEF7') + Array.from({ length: 8 }, (_, i) => line(0, 22 + i * 15, W, 22 + i * 15, '#BFD7EA', 0.9)).join('') + line(30, 0, 30, H, '#F4A6A6', 1)
      + rect(46, 28, 96, 16, '#FFF176', 'opacity="0.85"') + `<text x="48" y="41" font-size="15" fill="#1F3A93" font-family='${HAND}'>Wichtig!</text>`
      + group(path('M56 100 l10 -30 l10 30 Z', 'none') + circle(66, 62, 8, 'none') + path('M96 84 l40 0 m-8 -7 l8 7 l-8 7', 'none') + path('M160 96 c-12 -20 20 -34 22 -12 c14 -18 36 4 14 18 l-18 14Z', 'none')
        + path('M150 60 l6 6 l12 -14', 'none') + path('M40 118 q20 -8 40 0 t40 0', 'none'), 'stroke="#1F3A93" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" filter="url(#dr)"'),

    corporate: () => `<defs>${shadow('cs', 0, 3, 4, 0.14)}</defs>` + bg('#F3F6FA') + rect(0, 0, W, 24, '#0B2545') + circle(16, 12, 5, '#4EA8DE') + rect(28, 9, 50, 6, '#fff', 'rx="3" opacity="0.9"')
      + group(rect(16, 36, 126, 84, '#fff', 'rx="10"') + rect(154, 36, 70, 38, '#fff', 'rx="10"') + rect(154, 82, 70, 38, '#0B2545', 'rx="10"'), 'filter="url(#cs)"')
      + path('M28 100 L52 84 L74 92 L98 66 L130 58', 'none', 'stroke="#1D6FD6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"') + circle(130, 58, 4, '#1D6FD6')
      + rect(28, 48, 46, 6, '#0B2545', 'rx="3"') + text(164, 62, '+24 %', 15, '#0B2545', 'font-weight="700"') + rect(164, 96, 38, 5, '#fff', 'rx="2.5" opacity="0.9"') + rect(164, 106, 26, 5, '#4EA8DE', 'rx="2.5"'),

    newspaper: () => `<defs>${dots('zd', 3.4, 1.1, '#111')}${paper('zp', 0.14, 6)}</defs>` + bg('#EFE9DC') + line(12, 14, 228, 14, '#111', 2.5) + line(12, 19, 228, 19, '#111', 0.8)
      + `<text x="120" y="50" font-size="32" font-weight="700" fill="#111" text-anchor="middle" font-family='${SERIF}'>EXTRABLATT</text>` + line(12, 58, 228, 58, '#111', 0.8)
      + rect(12, 66, 84, 56, '#D8D2C4') + rect(12, 66, 84, 56, 'url(#zd)', 'opacity="0.55"') + circle(70, 84, 11, '#111', 'opacity="0.75"') + path('M12 122 L12 104 Q40 86 62 108 T96 100 L96 122Z', '#111', 'opacity="0.8"')
      + [0, 1].map((col) => Array.from({ length: 10 }, (_, i) => rect(106 + col * 64, 68 + i * 5.6, i === 9 ? 30 : 56, 2.2, '#333')).join('')).join('') + grain('zp'),
  };

  window.STIL_BILDER = { draw: DRAW, width: W, height: H };
})();
