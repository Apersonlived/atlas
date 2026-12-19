const {
  app,
  BrowserWindow,
  Menu,
  Tray,
  ipcMain,
  nativeImage,
  screen,
  session,
  shell,
} = require('electron')
const fs = require('node:fs')
const path = require('node:path')

const DEFAULT_APP_URL = 'https://atlas-u2ib.onrender.com'
const OVERLAY_WIDTH = 388
const OVERLAY_HEIGHT = 196

function resolveAppUrl() {
  const raw = (process.env.ATLAS_URL || DEFAULT_APP_URL)
    .trim()
    .replace(/\/+$/, '')
  let parsed
  try {
    parsed = new URL(raw)
  } catch {
    throw new Error('ATLAS_URL must be a valid http(s) URL.')
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new Error('ATLAS_URL must use http or https.')
  }
  return raw
}

const APP_URL = resolveAppUrl()
const APP_ORIGIN = new URL(APP_URL).origin
const preloadPath = path.join(__dirname, 'preload.cjs')

let mainWindow = null
let overlayWindow = null
let overlayLoaded = false
let showOverlayWhenReady = false
let overlaySaveTimer = null
let tray = null
let isQuitting = false

function overlayStatePath() {
  return path.join(app.getPath('userData'), 'overlay-bounds.json')
}

function defaultOverlayPosition() {
  const { workArea } = screen.getPrimaryDisplay()
  return {
    x: Math.round(workArea.x + workArea.width - OVERLAY_WIDTH - 24),
    y: Math.round(workArea.y + workArea.height - OVERLAY_HEIGHT - 24),
  }
}

function loadOverlayPosition() {
  const fallback = defaultOverlayPosition()
  try {
    const parsed = JSON.parse(
      fs.readFileSync(overlayStatePath(), 'utf8'),
    )
    if (typeof parsed.x !== 'number' || typeof parsed.y !== 'number') {
      return fallback
    }
    const visible = screen.getAllDisplays().some(({ workArea }) => {
      return (
        parsed.x + OVERLAY_WIDTH > workArea.x + 40 &&
        parsed.x < workArea.x + workArea.width - 40 &&
        parsed.y + OVERLAY_HEIGHT > workArea.y + 40 &&
        parsed.y < workArea.y + workArea.height - 40
      )
    })
    return visible
      ? { x: Math.round(parsed.x), y: Math.round(parsed.y) }
      : fallback
  } catch {
    return fallback
  }
}

function saveOverlayPosition() {
  if (!overlayWindow || overlayWindow.isDestroyed()) {
    return
  }
  const [x, y] = overlayWindow.getPosition()
  try {
    fs.mkdirSync(path.dirname(overlayStatePath()), { recursive: true })
    fs.writeFileSync(overlayStatePath(), JSON.stringify({ x, y }))
  } catch (error) {
    console.error('Could not save focus overlay position.', error)
  }
}

function openExternal(url) {
  try {
    const parsed = new URL(url)
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
      void shell.openExternal(parsed.toString())
    }
  } catch {
    // Ignore malformed links from page content.
  }
}

function secureWebContents(contents) {
  contents.setWindowOpenHandler(({ url }) => {
    openExternal(url)
    return { action: 'deny' }
  })
  contents.on('will-navigate', (event, url) => {
    try {
      if (new URL(url).origin !== APP_ORIGIN) {
        event.preventDefault()
        openExternal(url)
      }
    } catch {
      event.preventDefault()
    }
  })
}

function securePreferences(extra = {}) {
  return {
    preload: preloadPath,
    contextIsolation: true,
    nodeIntegration: false,
    sandbox: true,
    ...extra,
  }
}

function createMainWindow() {
  const window = new BrowserWindow({
    width: 1320,
    height: 880,
    minWidth: 900,
    minHeight: 620,
    title: 'ATLAS',
    backgroundColor: '#f7f4ee',
    autoHideMenuBar: true,
    show: false,
    webPreferences: securePreferences({ backgroundThrottling: false }),
  })
  mainWindow = window
  secureWebContents(window.webContents)

  window.once('ready-to-show', () => {
    if (mainWindow === window) {
      window.show()
    }
  })
  window.on('close', (event) => {
    if (!isQuitting) {
      event.preventDefault()
      window.hide()
    }
  })
  window.on('closed', () => {
    if (mainWindow === window) {
      mainWindow = null
    }
  })

  void window.loadURL(`${APP_URL}/`)
}

function showMainWindow() {
  if (!mainWindow || mainWindow.isDestroyed()) {
    createMainWindow()
    return
  }
  if (mainWindow.isMinimized()) {
    mainWindow.restore()
  }
  mainWindow.show()
  mainWindow.focus()
}

function createOverlayWindow() {
  const position = loadOverlayPosition()
  const window = new BrowserWindow({
    width: OVERLAY_WIDTH,
    height: OVERLAY_HEIGHT,
    x: position.x,
    y: position.y,
    frame: false,
    transparent: true,
    resizable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    alwaysOnTop: true,
    hasShadow: false,
    show: false,
    backgroundColor: '#00000000',
    title: 'ATLAS Focus Timer',
    webPreferences: securePreferences({ backgroundThrottling: false }),
  })
  overlayWindow = window
  overlayLoaded = false
  window.setAlwaysOnTop(true, 'floating')
  window.setMenuBarVisibility(false)
  secureWebContents(window.webContents)

  window.webContents.on('did-finish-load', () => {
    if (overlayWindow !== window) {
      return
    }
    overlayLoaded = true
    if (showOverlayWhenReady) {
      showOverlayWhenReady = false
      window.showInactive()
    }
  })
  window.on('move', () => {
    clearTimeout(overlaySaveTimer)
    overlaySaveTimer = setTimeout(saveOverlayPosition, 300)
  })
  window.on('close', (event) => {
    if (!isQuitting) {
      event.preventDefault()
      window.hide()
    }
  })
  window.on('closed', () => {
    clearTimeout(overlaySaveTimer)
    if (overlayWindow === window) {
      overlayWindow = null
      overlayLoaded = false
    }
  })

  void window.loadURL(`${APP_URL}/focus-overlay`)
}

function ensureOverlay(show = false) {
  if (!overlayWindow || overlayWindow.isDestroyed()) {
    if (show) {
      showOverlayWhenReady = true
    }
    createOverlayWindow()
    return
  }
  if (show) {
    if (overlayLoaded) {
      overlayWindow.showInactive()
    } else {
      showOverlayWhenReady = true
    }
  }
}

function hideOverlay() {
  showOverlayWhenReady = false
  if (overlayWindow && !overlayWindow.isDestroyed()) {
    overlayWindow.hide()
  }
}

function registerIpc() {
  ipcMain.on('overlay:show', () => ensureOverlay(true))
  ipcMain.on('overlay:hide', hideOverlay)
  ipcMain.on('main:show', showMainWindow)
  ipcMain.on('focus:active', (event, active) => {
    // Only the main app window decides whether the overlay should appear.
    if (
      !mainWindow ||
      mainWindow.isDestroyed() ||
      event.sender !== mainWindow.webContents
    ) {
      return
    }
    if (active === true) {
      // Create the overlay hidden; the overlay route shows itself once it has
      // confirmed the active session so it never flashes a login or splash.
      ensureOverlay(false)
    } else {
      hideOverlay()
    }
  })
}

function createTray() {
  const iconPath = path.join(__dirname, 'assets', 'tray.png')
  const icon = nativeImage.createFromPath(iconPath)
  tray = new Tray(icon)
  tray.setToolTip('ATLAS Focus Timer')
  tray.setContextMenu(
    Menu.buildFromTemplate([
      { label: 'Open ATLAS', click: showMainWindow },
      { label: 'Show Focus Timer', click: () => ensureOverlay(true) },
      { label: 'Hide Focus Timer', click: hideOverlay },
      { type: 'separator' },
      {
        label: 'Quit ATLAS',
        click: () => {
          isQuitting = true
          app.quit()
        },
      },
    ]),
  )
  tray.on('click', showMainWindow)
  tray.on('double-click', showMainWindow)
}

const hasSingleInstanceLock = app.requestSingleInstanceLock()
if (!hasSingleInstanceLock) {
  app.quit()
} else {
  app.on('second-instance', () => {
    showMainWindow()
  })
  app.on('before-quit', () => {
    isQuitting = true
  })
  app.on('window-all-closed', () => {
    // Keep the tray and focus overlay available until the user quits.
  })
  app.whenReady().then(() => {
    app.setAppUserModelId('app.atlas.focus')
    // ATLAS does not request camera, microphone, location, or other device
    // permissions, and remote content should not be able to prompt for them.
    session.defaultSession.setPermissionRequestHandler(
      (_webContents, _permission, callback) => callback(false),
    )
    registerIpc()
    createMainWindow()
    createTray()
    app.on('activate', () => {
      showMainWindow()
    })
  })
}
