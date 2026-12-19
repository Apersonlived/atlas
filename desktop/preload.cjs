const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('atlasDesktop', {
  showOverlay: () => ipcRenderer.send('overlay:show'),
  hideOverlay: () => ipcRenderer.send('overlay:hide'),
  openMain: () => ipcRenderer.send('main:show'),
  setFocusActive: (active) => ipcRenderer.send('focus:active', Boolean(active)),
})
