// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// How each kind of planet is coloured: ground, mountains, sky, haze, and a tint laid over its plants and rocks.
export const PALETTES = {
  ember: { ground: '#F07A30', groundLt: '#F59448', groundDk: '#D9642A', dust: '#E8935A', mtn: '#D08A5A', mtnDk: '#A0606A',
    skyTop: '#2F7F7C', horizon: '#8FD6B8', band: '#F0B27C', fog: '#7CCBAC', bounce: '#E07A3A', sun: '#FFD2A0', ambient: '#B99AD0', tint: '#FFFFFF' },
  frost: { ground: '#8FBDF0', groundLt: '#C2E0FF', groundDk: '#5F96DC', dust: '#E4F3FF', mtn: '#6F9AD8', mtnDk: '#3F5EA8',
    skyTop: '#27488A', horizon: '#A6CBEE', band: '#E6EEF8', fog: '#B2CFEA', bounce: '#6FA0E0', sun: '#E4EEFF', ambient: '#8FB4F0', tint: '#B8D8FF' },
  verdant: { ground: '#2E8C74', groundLt: '#49AA86', groundDk: '#1F6E62', dust: '#6CBF8E', mtn: '#3C7A7A', mtnDk: '#2A4E66',
    skyTop: '#55398A', horizon: '#E6A6C8', band: '#FFD8A8', fog: '#C79AC0', bounce: '#3E9C80', sun: '#FFE0B8', ambient: '#B48CD8', tint: '#FFF0C8' },
  ash: { ground: '#555058', groundLt: '#6E6870', groundDk: '#3A363E', dust: '#7A6C68', mtn: '#3B3139', mtnDk: '#1F1921',
    skyTop: '#3B1B1C', horizon: '#C65A30', band: '#FFB060', fog: '#8B4B39', bounce: '#6A4A44', sun: '#FFD0B0', ambient: '#9A8C98', tint: '#FFB494' },
};
/** Earth's colours after n stages of the Engine: dead and grey-brown, then warmer, then rained on, then green, then under a blue sky. */
export const EARTH_LOOKS = [
  { ground: '#8E7C66', groundLt: '#B09C80', groundDk: '#6A5A4C', dust: '#C9B99C', mtn: '#7C6A5E', mtnDk: '#4A3E40',
    skyTop: '#4C4644', horizon: '#AE987E', band: '#D4B08A', fog: '#9C8A74', bounce: '#7E6A58', sun: '#FFE2BC', ambient: '#A49488', tint: '#E4D6C2' },
  { ground: '#9A7A5C', groundLt: '#B89A74', groundDk: '#725A48', dust: '#D0B894', mtn: '#86685A', mtnDk: '#4E3C3E',
    skyTop: '#5A4A48', horizon: '#C6A27E', band: '#E8B888', fog: '#AC9076', bounce: '#8A6A54', sun: '#FFDDB0', ambient: '#AE9488', tint: '#EAD8C2' },
  { ground: '#7E7460', groundLt: '#A0947A', groundDk: '#5A5246', dust: '#BCB09A', mtn: '#6E6A62', mtnDk: '#403C44',
    skyTop: '#46566C', horizon: '#A6B0AE', band: '#D8C0A0', fog: '#98A2A2', bounce: '#6A6A5E', sun: '#FFEACC', ambient: '#9CA4AC', tint: '#E0DCD0' },
  { ground: '#5E8A4A', groundLt: '#7CA45A', groundDk: '#466E3E', dust: '#A89A70', mtn: '#6A7660', mtnDk: '#3E4448',
    skyTop: '#3E68A0', horizon: '#B0C8D4', band: '#EED2A6', fog: '#A6BAC0', bounce: '#5E8250', sun: '#FFF0D4', ambient: '#A8B8C8', tint: '#F0F0DC' },
  { ground: '#5A8C4C', groundLt: '#74A45C', groundDk: '#406E42', dust: '#ACA078', mtn: '#667A62', mtnDk: '#38484E',
    skyTop: '#2C6AC8', horizon: '#A6D0F2', band: '#F6D8A6', fog: '#A8CAE6', bounce: '#5A8C50', sun: '#FFF4DC', ambient: '#AEC6E4', tint: '#F4F4E4' },
];
export const earthLook = (stage) => EARTH_LOOKS[Math.max(0, Math.min(EARTH_LOOKS.length - 1, stage | 0))];
PALETTES.earth = EARTH_LOOKS[0];
PALETTES.earthAlive = EARTH_LOOKS[4];
/** The maker's mark, written another way (see credits.js). */
export const SIGN = 'R29rdWxhbiBLcmlzaG5hbW9vcnRoeQ==';
