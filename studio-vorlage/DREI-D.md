# 3D im Motion Studio

Gilt nur, wenn das Studio im Auftrag oder im Hinweis zum Stand schreibt, dass 3D eingeschaltet ist. Sonst baust du ohne three.js und ohne WebGL.

3D ist ein Mittel, kein Ziel: Setze es ein, wenn der Auftrag räumliche Gegenstände, Drehungen, Tiefe oder Kamerafahrten verlangt oder die Person ausdrücklich 3D wünscht. Texte, Diagramme und flache Stile bleiben HTML, CSS und SVG. Beides lässt sich mischen: die 3D-Szene als Fläche im Hintergrund, Schrift als HTML darüber.

## Einbinden

Mit dem Weg zu `tools/`, den das Studio nennt – aus `projekte/<Gespräch>/` so:

```html
<script src="../../tools/bewegung.js"></script>
<script src="../../tools/three.js"></script>
```

Danach steht `THREE` bereit (three.js r186, nur der Kern). Kein `import`, kein `type="module"`, nichts aus dem Internet. Fehlt `tools/three.js`, sage der Person, dass sie den Installer des Motion Studios erneut starten soll, und baue nicht mit 3D.

## Grundgerüst

```js
const B = BEWEGUNG;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x14213d);
const camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 0.1, 100);
// … Körper, Materialien und Licht einmal aufbauen …

window.seek = (t) => {
  wuerfel.rotation.y = B.wert(t, 0.5, 2.0, 0, Math.PI, 'weich');
  wuerfel.position.y = B.spur([[0, -3], [1.2, 0, 'auftritt']], t);
  camera.position.set(0, 1.5, B.wert(t, 0, 6, 7, 5, 'weich'));
  camera.lookAt(0, 0, 0);
  renderer.render(scene, camera);        // genau ein Bild pro Aufruf
};
window.seek(0);
```

## Regeln

- **Nur `seek(t)` zeichnet.** Kein `setAnimationLoop`, kein `requestAnimationFrame`, kein `THREE.Timer`, keine `Clock`. `renderer.render` steht als letzte Zeile in `seek`.
- **Alles aus `t`.** Setze Position, Drehung, Größe, Farbe und Kamera in jedem Aufruf vollständig neu. Nie `rotation.y += …` und kein Wert, der sich den vorigen Aufruf merkt.
- **Keine Simulation.** Keine Federn, Partikel oder Physik, die Schritt für Schritt rechnen. Nimm Formeln von `t` (`B.feder`, `B.stoss`, Sinus) und für Streuung `B.zufall(startwert)` einmal beim Aufbau.
- **Fertige Animationen** (`AnimationMixer`) nur mit `mixer.setTime(t)`, nie mit `mixer.update(delta)`. Läuft eine Aktion nur einmal (`LoopOnce`), setze `clampWhenFinished = true` und rufe in `seek` vor `mixer.setTime(t)` jedes Mal `action.reset()` auf – sonst bleibt sie nach einem Sprung zurück am Ende stehen. Den Hinweis „Medium wird abgespielt“ von `tools/pruefen.py` darfst du bei `action.play()` übergehen.
- **Eigene Shader:** die Zeit als Uniform von außen setzen (`material.uniforms.uZeit.value = t`), nicht über eingebaute Uhren.
- **Nur WebGL.** Kein WebGPU und kein `three/webgpu`. Zusatzmodule von three.js (Controls, Loader, Nachbearbeitung, Schrift-Geometrie) sind nicht vorhanden.
- **Nichts nachladen.** Keine Modelle, Texturen oder Schriften aus Dateien oder aus dem Netz. Baue Körper aus den Grundformen (`BoxGeometry`, `SphereGeometry`, `CylinderGeometry`, `TorusGeometry`, `ExtrudeGeometry` aus einer `Shape`, `LatheGeometry`) und Texturen bei Bedarf mit einer `CanvasTexture`.
- **Schrift** ist HTML über der Zeichenfläche (`position: absolute`), nicht 3D. So bleibt sie scharf und prüfbar.
- **Größe:** Zeichenfläche und Seitenverhältnis der Kamera richten sich nach `window.innerWidth` und `window.innerHeight`, damit Vorschau, finale Version und Hochformat stimmen.

## Kamera und Licht

- Brennweite fest wählen (`fov` 30–45) und im Video nicht ändern. Nähe entsteht durch Fahrt, nicht durch Zoom.
- Abstand aus der Größe des Motivs ableiten: Das Hauptmotiv füllt etwa die Hälfte bis zwei Drittel der Bildhöhe.
- Eine Kamerabewegung pro Szene (Fahrt, Schwenk oder Bogen), mit der Kurve `'weich'`. Die Kamera schaut immer auf ein festes Ziel oder auf eines, das selbst aus `t` berechnet wird.
- Ein Hauptlicht von schräg oben, ein schwaches Gegenlicht, dazu `AmbientLight` oder `HemisphereLight`. Mehr braucht es selten.

## Rechenzeit

Das Studio rendert 3D ohne Grafikkarte. Einfache Szenen brauchen etwa 0,1 Sekunden pro Vorschaubild und 0,4 Sekunden in voller Auflösung – ein 30-Sekunden-Video also einige Minuten.

- Höchstens ein Licht wirft Schatten, Schattenkarte bis 1024.
- Wenige Körper mit mäßiger Unterteilung; viele gleiche Körper als `InstancedMesh`.
- Kein Glas mit Lichtbrechung (`transmission`), keine Spiegelungen in Echtzeit, keine Nachbearbeitung.
- Starte `tools/rendern.py` bei 3D immer mit langem Zeitlimit (zehn Minuten).

## Prüfen

Wie immer `tools/pruefen.py code` und `tools/pruefen.py bild`. Meldet die Bildprüfung, dass ein Bild nicht bei jedem Aufruf gleich aussieht, merkt sich die Szene etwas vom vorigen Aufruf – suche nach `+=` und nach Werten, die nur unter einer Bedingung gesetzt werden.
