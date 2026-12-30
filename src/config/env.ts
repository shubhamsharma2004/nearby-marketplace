/** Public build-time settings. Never add secrets here: VITE_ values ship to the browser. */
export const env = {
  tileUrl: import.meta.env.VITE_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
}
