/**
 * Tabs of station and place pages: /station/:id (overview), /station/:id/history, …
 * Shared by the router and the edge worker (keep this module framework-free).
 */
export const LOCATION_TABS = ['overview', 'history', 'climate', 'climate-change', 'about'] as const;
export type LocationTab = (typeof LOCATION_TABS)[number];

export const tabOf = (value: unknown): LocationTab =>
  LOCATION_TABS.includes(value as LocationTab) ? (value as LocationTab) : 'overview';

/** Path of a tab below its station or place: '' for the overview, else '/history', … */
export const tabPath = (tab: LocationTab): string => (tab === 'overview' ? '' : `/${tab}`);

/** Query of the history (date range, table view): also used by links from before there were tabs */
export const isHistoryQuery = (query: Record<string, unknown>): boolean => 't' in query || 'view' in query;
