export {}

declare global {
  interface Window {
    atlasDesktop?: {
      showOverlay: () => void
      hideOverlay: () => void
      openMain: () => void
      setFocusActive: (active: boolean) => void
    }
  }
}
