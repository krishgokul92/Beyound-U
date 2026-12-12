// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// What factions trade in: kept apart from factions.js so the trade tables load after the item list.
import { ITEMS } from './sim.js';
import { NATURAL } from './world.js';
import { PRICES } from './society.js';
/** A world's own gem and ore. */
export const NATURAL_OF = (kind) => Object.keys(NATURAL).filter((k) => NATURAL[k].kind === kind && (NATURAL[k].cls === 'gem' || NATURAL[k].cls === 'ore'));
export const PRICES_OF = (k) => (ITEMS[k] ? PRICES[ITEMS[k].cls] : null);
export { ITEMS };
