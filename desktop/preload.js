// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// What the game can ask of the window it is in (game/src/ui/desktop.js): nothing else of the computer is open to it.
const { contextBridge, ipcRenderer } = require('electron');
let full = ipcRenderer.sendSync('is-full');
ipcRenderer.on('full', (_, on) => { full = on; dispatchEvent(new Event('beyound-full')); });
contextBridge.exposeInMainWorld('beyoundWindow', {
  quit: () => ipcRenderer.send('quit'),
  isFull: () => full,
  setFull: (on) => ipcRenderer.send('set-full', on),
});
