/* Bewegungsbaukasten des Motion Studios.
   Jede Funktion rechnet allein aus ihren Eingaben: keine Uhr, kein Zustand, kein Zufall ohne Startwert.
   Einbinden: <script src="../../tools/bewegung.js"></script>, danach steht window.BEWEGUNG bereit.

   Der Bezier-Löser, die benannten Verläufe und die Feder in geschlossener Form folgen dem Vorbild
   von ease.js aus AThevon/genjutsu (MIT, Copyright (c) 2026 Adrien Thevon). */
(function () {
  'use strict';

  const NEWTON_STEPS = 8;
  const BISECTION_STEPS = 40;
  const PRECISION = 1e-6;
  const BACK_OVERSHOOT = 1.70158;

  // Kurven nach Rolle (siehe „Bewegung“ in STUDIO-REGELN.md) und die üblichen CSS-Namen.
  const BEZIERS = {
    linear: [0, 0, 1, 1],
    auftritt: [0.16, 1, 0.3, 1],
    abgang: [0.7, 0, 0.84, 0],
    weich: [0.65, 0, 0.35, 1],
    ueberschwung: [0.34, 1.56, 0.64, 1],
    ease: [0.25, 0.1, 0.25, 1],
    'ease-in': [0.42, 0, 1, 1],
    'ease-out': [0, 0, 0.58, 1],
    'ease-in-out': [0.42, 0, 0.58, 1],
  };

  const begrenzen = (wert, unten = 0, oben = 1) => Math.min(oben, Math.max(unten, wert));

  /** Löst eine CSS-Kurve cubic-bezier(x1, y1, x2, y2): Fortschritt 0–1 hinein, Wert heraus. */
  function bezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const sampleX = (s) => ((ax * s + bx) * s + cx) * s;
    const sampleY = (s) => ((ay * s + by) * s + cy) * s;
    const slopeX = (s) => (3 * ax * s + 2 * bx) * s + cx;
    return (x) => {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      let s = x;
      for (let i = 0; i < NEWTON_STEPS; i += 1) {
        const error = sampleX(s) - x;
        if (Math.abs(error) < PRECISION) return sampleY(s);
        const slope = slopeX(s);
        if (Math.abs(slope) < PRECISION) break;
        s -= error / slope;
      }
      let low = 0, high = 1;
      s = x;
      for (let i = 0; i < BISECTION_STEPS; i += 1) {
        const found = sampleX(s);
        if (Math.abs(found - x) < PRECISION) break;
        if (found < x) low = s; else high = s;
        s = (low + high) / 2;
      }
      return sampleY(s);
    };
  }

  const outOf = (f) => (p) => 1 - f(1 - p);
  const inOutOf = (f) => (p) => (p < 0.5 ? f(p * 2) / 2 : 1 - f((1 - p) * 2) / 2);

  function bounceOut(p) {
    const n = 7.5625, d = 2.75;
    if (p < 1 / d) return n * p * p;
    if (p < 2 / d) { const q = p - 1.5 / d; return n * q * q + 0.75; }
    if (p < 2.5 / d) { const q = p - 2.25 / d; return n * q * q + 0.9375; }
    const q = p - 2.625 / d;
    return n * q * q + 0.984375;
  }

  // Grundformen als „in“-Verlauf; „power2.out“, „back.inOut“ usw. werden daraus abgeleitet.
  const BASES = {
    power1: (p) => p * p,
    power2: (p) => p * p * p,
    power3: (p) => p * p * p * p,
    power4: (p) => p * p * p * p * p,
    sine: (p) => 1 - Math.cos((p * Math.PI) / 2),
    expo: (p) => (p === 0 ? 0 : Math.pow(2, 10 * (p - 1))),
    circ: (p) => 1 - Math.sqrt(Math.max(0, 1 - p * p)),
    back: (p) => p * p * ((BACK_OVERSHOOT + 1) * p - BACK_OVERSHOOT),
    bounce: (p) => 1 - bounceOut(1 - p),
  };

  function named(name) {
    const match = /^([a-z0-9]+)\.(in|out|inout)$/i.exec(name);
    if (!match) return null;
    const base = BASES[match[1].toLowerCase()];
    if (!base) return null;
    const direction = match[2].toLowerCase();
    if (direction === 'in') return base;
    return direction === 'out' ? outOf(base) : inOutOf(base);
  }

  /** Macht aus einem Namen, vier Zahlen oder einer Funktion einen Verlauf (Fortschritt 0–1 → Wert). */
  function kurve(angabe) {
    if (typeof angabe === 'function') return angabe;
    if (angabe === undefined || angabe === null) return bezier(...BEZIERS.weich);
    if (Array.isArray(angabe) && angabe.length === 4 && angabe.every(Number.isFinite)) return bezier(...angabe);
    const name = String(angabe).trim();
    const fixed = BEZIERS[name.toLowerCase()];
    const found = fixed ? bezier(...fixed) : named(name);
    if (!found) throw new Error('Unbekannte Kurve: ' + name);
    return found;
  }

  /** Anteil 0–1, den eine Bewegung zur Zeit t zurückgelegt hat. Vor dem Start 0, nach dem Ende 1. */
  function fortschritt(t, start, dauer, angabe) {
    if (!(dauer > 0)) return t >= start ? 1 : 0;
    return kurve(angabe)(begrenzen((t - start) / dauer));
  }

  const mischen = (von, nach, anteil) => von + (nach - von) * anteil;

  /** Wert einer Bewegung von → nach zur Zeit t. */
  function wert(t, start, dauer, von, nach, angabe) {
    return mischen(von, nach, fortschritt(t, start, dauer, angabe));
  }

  /** Liest eine Spur aus Stützpunkten [[zeit, wert, kurve], …]. Die Kurve gilt für den Weg zu diesem Punkt. */
  function spur(punkte, t) {
    if (!Array.isArray(punkte) || punkte.length === 0) throw new Error('Eine Spur braucht mindestens einen Punkt.');
    if (t <= punkte[0][0]) return punkte[0][1];
    for (let i = 1; i < punkte.length; i += 1) {
      const [zeit, ziel, angabe] = punkte[i];
      const [vorher, ausgang] = punkte[i - 1];
      if (t < zeit) return wert(t, vorher, zeit - vorher, ausgang, ziel, angabe);
    }
    return punkte[punkte.length - 1][1];
  }

  /** Kurzer Ausschlag nach einem Ereignis: steigt in „anstieg“ Sekunden auf 1 und klingt in „abfall“ ab. */
  function stoss(alter, anstieg, abfall) {
    if (alter <= 0) return 0;
    if (alter < anstieg) return kurve('auftritt')(alter / anstieg);
    return 1 - kurve('weich')(begrenzen((alter - anstieg) / abfall));
  }

  /** Gedämpfte Feder von 0 nach 1 als Formel: alter in Sekunden seit dem Start. Nur für Position und Größe. */
  function feder(alter, steife = 170, daempfung = 26, masse = 1) {
    if (alter <= 0) return 0;
    const eigen = Math.sqrt(steife / masse);
    const grad = daempfung / (2 * Math.sqrt(steife * masse));
    if (grad < 1) {
      const schwing = eigen * Math.sqrt(1 - grad * grad);
      return 1 - Math.exp(-grad * eigen * alter)
        * (Math.cos(schwing * alter) + ((grad * eigen) / schwing) * Math.sin(schwing * alter));
    }
    if (grad - 1 < PRECISION) return 1 - Math.exp(-eigen * alter) * (1 + eigen * alter);
    const wurzel = eigen * Math.sqrt(grad * grad - 1);
    const r1 = -grad * eigen + wurzel, r2 = -grad * eigen - wurzel;
    const a = r2 / (r1 - r2);
    return 1 + a * Math.exp(r1 * alter) + (-1 - a) * Math.exp(r2 * alter);
  }

  /** Startzeit des Elements Nummer „index“ bei versetzten Einsätzen. */
  const staffel = (start, index, abstand) => start + index * abstand;

  /** Zeit in ganzen Schritten, z. B. 12 pro Sekunde für Knet- und Papierschnitt-Look. */
  const stufen = (t, proSekunde) => Math.floor(t * proSekunde + PRECISION) / proSekunde;

  /** Zufallsgenerator mit festem Startwert: liefert bei gleichem Startwert immer dieselbe Zahlenfolge (0–1). */
  function zufall(startwert) {
    let state = (Math.floor(startwert) >>> 0) || 1;
    return () => {
      state = (state + 0x6d2b79f5) >>> 0;
      let mixed = Math.imul(state ^ (state >>> 15), state | 1);
      mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
      return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
    };
  }

  window.BEWEGUNG = Object.freeze({
    kurve, fortschritt, wert, spur, stoss, feder, staffel, stufen, zufall, mischen, begrenzen, bezier,
  });
})();
