import { defineStore } from 'pinia';

// Get state from localStorage
let state: Record<string, string | boolean> = {};
if (typeof window !== 'undefined') {
  const settings = window.localStorage.getItem('settings');
  state = settings ? JSON.parse(settings) : {};
  // Left over from the former cookie modal (ad consent is now Google's consent message)
  delete state.returning;
  delete state.personalizedAds;
}

// Define store
export const useSettingsStore = defineStore('settings', {
  state: () => ({
    imperial: false,
    model: true,
    timezone: true,
    /** Maps: station density, index into MAP_DENSITIES (src/components/maps/parameters.ts) */
    mapDensity: 2,
    /** Maps: values with decimals (as in the station details, see detailDigits) */
    mapDecimals: false,
    dismiss: {
      guide: {}
    },
    ...state
  }),
  getters: {
    units(state) {
      if (state.imperial === false) {
        return {
          temp: '°C',
          prcp: 'mm',
          wspd: 'km/h'
        };
      } else {
        return {
          temp: '°F',
          prcp: 'in',
          wspd: 'mph'
        };
      }
    },
    unitPrecision(state) {
      if (state.imperial === false) {
        return {
          prcp: 1
        };
      } else {
        return {
          prcp: 3
        };
      }
    }
  }
});
