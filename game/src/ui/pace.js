// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Is this computer too slow for full graphics? Fed how long each frame of real play took, it says so once the game has been
// slow for two whole stretches running: a hitch while something loads, or one busy moment, is not a slow computer.
export const SLOW = { warm: 5, stretch: 12, fps: 28, hidden: 0.5 };       // seconds let go at the start; seconds in a stretch; slower than this is slow; a longer gap means the browser was holding the game back

export function createPace() {
  let warm = SLOW.warm, time = 0, frames = 0, slow = 0;
  return {
    /** One frame that took dt seconds. True while the last two stretches were both slow. */
    add(dt) {
      if (dt > SLOW.hidden) { time = frames = 0; return slow >= 2; }                          // the window was covered or in the background
      if (warm > 0) { warm -= dt; return false; }
      time += dt; frames++;
      if (time >= SLOW.stretch) { slow = frames / time < SLOW.fps ? slow + 1 : 0; time = frames = 0; }
      return slow >= 2;
    },
  };
}
