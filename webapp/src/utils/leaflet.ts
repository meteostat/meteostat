const useLeaflet = async () => {
  return await import('leaflet');
};

const OSM_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors';

/**
 * Base map tiles.
 *
 * Production: CARTO Voyager raster tiles; requests without a key are answered with "API key required" tiles.
 * Development (vite dev server): OpenStreetMap's standard tiles, as the CARTO key isn't valid for localhost.
 * Keep OSM to development only: its tile usage policy doesn't allow heavy production use.
 */
export const TILE_URL = import.meta.env.DEV
  ? 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
  : `https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png?key=${import.meta.env.VITE_CARTO_API_KEY ?? ''}`;

export const TILE_ATTRIBUTION = import.meta.env.DEV
  ? OSM_ATTRIBUTION
  : `${OSM_ATTRIBUTION}, <a href="https://carto.com/attribution" target="_blank" rel="noopener noreferrer">CARTO</a>`;

/** Highest zoom level both tile servers provide */
export const TILE_MAX_ZOOM = 18;

export default useLeaflet;
