// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The opening film: a video over the whole screen (public/film/, cut together by art/film/film.py), with its words written
// here so they can be translated, and a Skip button. Whatever goes wrong with it, the game starts all the same.
import { actionOfEvent, kbd, usingPad } from './controls.js';

/** What is said, and when: [from, to (seconds into the film), the lines]. The first is a child's note, found again later in the ruins on Earth. */
const WORDS = [[1.3, 6.0, ['“Dad says the sky was blue when he was little.', 'I drew it blue anyway.”']]];
const FADE = 0.8, PATIENCE = 15000;                  // how long a line takes to come and go; how long to wait for a film that does not arrive

/**
 * Plays the film over `root`. small: the smaller copy. volume: 0..1. done(): called once, when it has ended, was skipped or
 * could not be shown; the last black of it then fades away over the game.
 */
export function playFilm(root, { small = false, volume = 1, done }) {
  const el = document.createElement('div'); el.className = 'film';
  el.innerHTML = `<video playsinline preload="auto" disablepictureinpicture></video><p class="words"></p><div class="wait"><i></i></div>
    <button class="begin">${usingPad() ? `Press ${kbd('Space')} to begin` : document.body.classList.contains('touch-on') ? 'Tap to begin' : 'Press any key to begin'}</button>
    <button class="skip">Skip${document.body.classList.contains('touch-on') && !usingPad() ? '' : ' ' + kbd('Escape')}</button>`;
  root.appendChild(el);
  const video = el.querySelector('video'), words = el.querySelector('.words');
  let over = false, asking = false, said = -1, frame = 0, rest = 0;
  video.volume = Math.max(0, Math.min(1, volume)); video.muted = volume <= 0;

  function finish() {
    if (over) return; over = true;
    cancelAnimationFrame(frame); clearTimeout(rest); clearTimeout(late);
    removeEventListener('keydown', key); removeEventListener('pointermove', stir); document.removeEventListener('visibilitychange', look);
    video.pause(); el.classList.add('leaving');
    done();
    setTimeout(() => { video.removeAttribute('src'); video.load(); el.remove(); }, 1500);         // let the film's memory go
  }
  /** Start it. A browser may refuse sound before the player has touched the page: then ask for a key first, and if even that is not enough, play it silently. */
  async function start(last = false) {
    try { await video.play(); asking = false; el.classList.remove('ask'); }
    catch (e) {
      if (over) return;
      if (e.name !== 'NotAllowedError') return e.name === 'AbortError' ? undefined : finish();
      if (last) { video.muted = true; video.play().then(() => { asking = false; el.classList.remove('ask'); }, finish); } else { asking = true; el.classList.add('ask'); }
    }
  }
  const key = (e) => { stir(); const code = actionOfEvent(e); if (code === 'Escape') finish(); else if (asking && !e.repeat) start(true); };
  /** The button and the mouse go away while nobody moves. */
  function stir() { el.classList.remove('idle'); clearTimeout(rest); rest = setTimeout(() => el.classList.add('idle'), 2600); }
  const look = () => { if (document.hidden) video.pause(); else if (!asking) start(); };          // another tab is in front: the film waits

  el.querySelector('.skip').addEventListener('click', (e) => { e.stopPropagation(); finish(); });
  el.addEventListener('click', () => { if (asking) start(true); else stir(); });
  addEventListener('keydown', key); addEventListener('pointermove', stir, { passive: true }); document.addEventListener('visibilitychange', look);
  video.addEventListener('ended', finish); video.addEventListener('error', finish);
  for (const [type, on] of [['waiting', true], ['playing', false], ['canplay', false]]) video.addEventListener(type, () => el.classList.toggle('waiting', on));
  const late = setTimeout(() => { if (video.readyState < 3) finish(); }, PATIENCE);

  (function tick() {
    if (over) return; frame = requestAnimationFrame(tick);
    const t = video.currentTime, n = WORDS.findIndex(([a, b]) => t >= a && t <= b);
    if (n !== said) { said = n; words.replaceChildren(...(n < 0 ? [] : WORDS[n][2].map((line) => { const s = document.createElement('span'); s.textContent = line; return s; }))); }
    if (n >= 0) words.style.opacity = Math.min(1, (t - WORDS[n][0]) / FADE, (WORDS[n][1] - t) / FADE);
  })();
  el.classList.add('waiting'); stir();
  video.src = `./film/${small ? 'opening-small' : 'opening'}.mp4`;
  if (!document.hidden) start();
  return { finish, video };
}
