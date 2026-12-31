/**
 * SEO metadata shared by the Vue app and the edge worker (worker/index.ts).
 *
 * Keep this module framework-free: it is bundled into the Cloudflare Worker,
 * which cannot import .vue files or vue-i18n.
 */
import { SUPPORTED_LOCALES, DEFAULT_LOCALE } from '../i18n/locales';
import type { LocationTab } from './tabs';

export const SITE_URL = 'https://meteostat.net';
export const SITE_NAME = 'Meteostat';

type Localized = Record<string, string>;

/** Default title and description (home page and pages without specific metadata) */
export const APP_TITLE: Localized = {
  en: "The Weather's Record Keeper",
  de: 'Wetterrückblick und Klimadaten',
  it: "L'archivio del meteo",
  es: 'El archivo del tiempo',
  nl: 'Het geheugen van het weer',
  fr: 'La mémoire de la météo',
  pt: 'O arquivo do tempo',
  ru: 'Летопись погоды'
};

export const APP_DESCRIPTION: Localized = {
  en: 'Weather and climate database providing detailed weather data for thousands of weather stations and places worldwide.',
  de: 'Wetter- und Klimadatenbank mit detaillierten Wetteraufzeichnungen und Klimastatistiken für tausende Wetterstationen und Orte weltweit.',
  it: 'Database meteo e climatico con dati dettagliati e statistiche climatiche per migliaia di stazioni meteo e luoghi in tutto il mondo.',
  es: 'Base de datos meteorológica y climática con datos detallados de miles de estaciones meteorológicas y lugares de todo el mundo.',
  nl: 'Weer- en klimaatdatabase met gedetailleerde weergegevens en klimaatstatistieken voor duizenden weerstations en locaties wereldwijd.',
  fr: 'Base de données météorologiques et climatiques offrant des données détaillées pour des milliers de stations météo et de lieux dans le monde entier.',
  pt: 'Base de dados meteorológicos e climáticos com dados detalhados e estatísticas climáticas de milhares de estações meteorológicas e locais em todo o mundo.',
  ru: 'База данных о погоде и климате с подробными данными тысяч метеостанций и мест по всему миру.'
};

/** Title suffix for station and place pages (overview) */
const DASHBOARD_TITLE: Localized = {
  en: 'Weather History & Climate',
  de: 'Wetterrückblick & Klimadaten',
  it: 'Storico meteo e clima',
  es: 'Historial meteorológico y clima',
  nl: 'Weerhistorie & klimaat',
  fr: 'Historique météo et climat',
  pt: 'Histórico meteorológico e clima',
  ru: 'Архив погоды и климат'
};

/** Weather maps page */
const MAPS_TITLE: Localized = {
  en: 'Weather Maps',
  de: 'Wetterkarten',
  it: 'Mappe meteo',
  es: 'Mapas meteorológicos',
  nl: 'Weerkaarten',
  fr: 'Cartes météo',
  pt: 'Mapas meteorológicos',
  ru: 'Карты погоды'
};

const MAPS_DESCRIPTION: Localized = {
  en: 'Interactive weather maps with live, hourly, daily and monthly data from thousands of stations worldwide, plus climate normals, anomalies and radar.',
  de: 'Interaktive Wetterkarten mit aktuellen, stündlichen, täglichen und monatlichen Daten tausender Stationen weltweit, dazu Klimanormalwerte, Abweichungen und Radar.',
  it: 'Mappe meteo interattive con dati attuali, orari, giornalieri e mensili di migliaia di stazioni nel mondo, oltre a valori normali, anomalie e radar.',
  es: 'Mapas meteorológicos interactivos con datos actuales, horarios, diarios y mensuales de miles de estaciones del mundo, además de valores normales, anomalías y radar.',
  nl: 'Interactieve weerkaarten met actuele, uurlijkse, dagelijkse en maandelijkse gegevens van duizenden stations wereldwijd, plus klimaatnormalen, afwijkingen en radar.',
  fr: 'Cartes météo interactives avec données actuelles, horaires, journalières et mensuelles de milliers de stations dans le monde, plus normales, anomalies et radar.',
  pt: 'Mapas meteorológicos interativos com dados atuais, horários, diários e mensais de milhares de estações no mundo, além de normais, anomalias e radar.',
  ru: 'Интерактивные карты погоды с текущими, почасовыми, суточными и месячными данными тысяч станций мира, а также климатические нормы, аномалии и радар.'
};

const STATION_DESCRIPTION: Localized = {
  en: 'Historical weather and climate data for the weather station {name} ({country}) with information on temperature, precipitation and more.',
  de: 'Wetterrückblick und Klimadaten für die Wetterstation {name} ({country}) mit Informationen zu Temperatur, Niederschlag und mehr.',
  it: 'Dati meteorologici e climatici storici per la stazione meteo {name} ({country}) con informazioni su temperatura, precipitazioni e altro.',
  es: 'Datos meteorológicos y climáticos históricos de la estación meteorológica {name} ({country}), con información sobre temperatura, precipitaciones y mucho más.',
  nl: 'Historische weer- en klimaatgegevens voor het weerstation {name} ({country}) met informatie over temperatuur, neerslag en meer.',
  fr: 'Données météorologiques et climatiques historiques pour la station météorologique {name} ({country}) avec des informations sur la température, les précipitations et plus encore.',
  pt: 'Dados meteorológicos e climáticos históricos da estação meteorológica {name} ({country}), com informações sobre temperatura, precipitação e muito mais.',
  ru: 'Исторические данные о погоде и климате для метеостанции {name} ({country}) с информацией о температуре, осадках и многом другом.'
};

const PLACE_DESCRIPTION: Localized = {
  en: 'Historical weather and climate data for {name} ({country}) with information on temperature, precipitation and more.',
  de: 'Wetterrückblick und Klimadaten für {name} ({country}) mit Informationen zu Temperatur, Niederschlag und mehr.',
  it: 'Dati meteorologici e climatici storici per {name} ({country}) con informazioni su temperatura, precipitazioni e altro.',
  es: 'Datos meteorológicos y climáticos históricos de {name} ({country}), con información sobre temperatura, precipitaciones y mucho más.',
  nl: 'Historische weer- en klimaatgegevens voor {name} ({country}) met informatie over temperatuur, neerslag en meer.',
  fr: 'Données météorologiques et climatiques historiques pour {name} ({country}) avec des informations sur la température, les précipitations et plus encore.',
  pt: 'Dados meteorológicos e climáticos históricos de {name} ({country}), com informações sobre temperatura, precipitação e muito mais.',
  ru: 'Исторические данные о погоде и климате для {name} ({country}) с информацией о температуре, осадках и многом другом.'
};

const HISTORY_TITLE: Localized = {
  en: 'Historical Weather Data',
  de: 'Historische Wetterdaten',
  it: 'Dati meteo storici',
  es: 'Datos meteorológicos históricos',
  nl: 'Historische weergegevens',
  fr: 'Données météo historiques',
  pt: 'Dados meteorológicos históricos',
  ru: 'Исторические данные о погоде'
};

const CLIMATE_TITLE: Localized = {
  en: 'Climate Normals & Averages',
  de: 'Klimatabelle & Normalwerte',
  it: 'Clima e valori normali',
  es: 'Clima y valores normales',
  nl: 'Klimaat en normalen',
  fr: 'Climat et normales',
  pt: 'Clima e valores normais',
  ru: 'Климат и климатические нормы'
};

const CLIMATE_CHANGE_TITLE: Localized = {
  en: 'Climate Change & Warming Stripes',
  de: 'Klimawandel & Warming Stripes',
  it: 'Cambiamento climatico e strisce del riscaldamento',
  es: 'Cambio climático y franjas del calentamiento',
  nl: 'Klimaatverandering en opwarmingsstrepen',
  fr: 'Changement climatique et bandes du réchauffement',
  pt: 'Alterações climáticas e riscas do aquecimento',
  ru: 'Изменение климата и полосы потепления'
};

const HISTORY_DESCRIPTION: Localized = {
  en: 'Hourly, daily and monthly weather history for {name} ({country}): temperature, precipitation, wind, sunshine and more as charts and table.',
  de: 'Stündliche, tägliche und monatliche Wetterdaten für {name} ({country}): Temperatur, Niederschlag, Wind, Sonnenschein und mehr als Diagramm und Tabelle.',
  it: 'Storico meteo orario, giornaliero e mensile per {name} ({country}): temperatura, precipitazioni, vento, soleggiamento e altro in grafici e tabelle.',
  es: 'Historial meteorológico horario, diario y mensual de {name} ({country}): temperatura, precipitación, viento, sol y más en gráficos y tablas.',
  nl: 'Weerhistorie per uur, dag en maand voor {name} ({country}): temperatuur, neerslag, wind, zonneschijn en meer als grafiek en tabel.',
  fr: 'Historique météo horaire, journalier et mensuel pour {name} ({country}) : température, précipitations, vent, ensoleillement et plus en graphiques et tableaux.',
  pt: 'Histórico meteorológico horário, diário e mensal de {name} ({country}): temperatura, precipitação, vento, sol e mais em gráficos e tabelas.',
  ru: 'Почасовой, суточный и месячный архив погоды для {name} ({country}): температура, осадки, ветер, солнечное сияние и другое в графиках и таблицах.'
};

const CLIMATE_DESCRIPTION: Localized = {
  en: 'Climate of {name} ({country}): average temperature, precipitation and sunshine for each month, with climate normals for several reference periods.',
  de: 'Klima in {name} ({country}): durchschnittliche Temperatur, Niederschlag und Sonnenschein für jeden Monat, mit Klimanormalwerten mehrerer Referenzperioden.',
  it: 'Clima di {name} ({country}): temperatura media, precipitazioni e soleggiamento per ogni mese, con i valori normali di più periodi di riferimento.',
  es: 'Clima de {name} ({country}): temperatura media, precipitación y sol de cada mes, con valores normales de varios periodos de referencia.',
  nl: 'Klimaat van {name} ({country}): gemiddelde temperatuur, neerslag en zonneschijn per maand, met klimaatnormalen voor meerdere referentieperiodes.',
  fr: 'Climat de {name} ({country}) : température moyenne, précipitations et ensoleillement de chaque mois, avec les normales de plusieurs périodes de référence.',
  pt: 'Clima de {name} ({country}): temperatura média, precipitação e sol de cada mês, com valores normais de vários períodos de referência.',
  ru: 'Климат: {name} ({country}). Средняя температура, осадки и солнечное сияние по месяцам, климатические нормы за несколько базовых периодов.'
};

const CLIMATE_CHANGE_DESCRIPTION: Localized = {
  en: 'How the climate has changed in {name} ({country}): warming stripes, annual temperatures, trends and decades from all available measurements.',
  de: 'So hat sich das Klima in {name} ({country}) verändert: Warming Stripes, Jahrestemperaturen, Trends und Jahrzehnte aus allen verfügbaren Messungen.',
  it: 'Come è cambiato il clima a {name} ({country}): strisce del riscaldamento, temperature annuali, tendenze e decenni da tutte le misurazioni disponibili.',
  es: 'Cómo ha cambiado el clima en {name} ({country}): franjas del calentamiento, temperaturas anuales, tendencias y décadas con todas las mediciones disponibles.',
  nl: 'Hoe het klimaat in {name} ({country}) is veranderd: opwarmingsstrepen, jaartemperaturen, trends en decennia uit alle beschikbare metingen.',
  fr: 'Comment le climat a changé à {name} ({country}) : bandes du réchauffement, températures annuelles, tendances et décennies d’après toutes les mesures disponibles.',
  pt: 'Como o clima mudou em {name} ({country}): riscas do aquecimento, temperaturas anuais, tendências e décadas com todas as medições disponíveis.',
  ru: 'Как изменился климат: {name} ({country}). Полосы потепления, годовые температуры, тренды и десятилетия по всем доступным измерениям.'
};

const STATION_ABOUT_TITLE: Localized = {
  en: 'Station Details & Data Inventory',
  de: 'Stationsdetails & Datenbestand',
  it: 'Dettagli della stazione e dati disponibili',
  es: 'Detalles de la estación y datos disponibles',
  nl: 'Stationsgegevens en beschikbare data',
  fr: 'Détails de la station et données disponibles',
  pt: 'Detalhes da estação e dados disponíveis',
  ru: 'Сведения о станции и доступные данные'
};

const STATION_ABOUT_DESCRIPTION: Localized = {
  en: 'About the weather station {name} ({country}): location, identifiers and which weather data is available since when and from which sources.',
  de: 'Über die Wetterstation {name} ({country}): Standort, Kennungen und welche Wetterdaten seit wann und aus welchen Quellen vorliegen.',
  it: 'Informazioni sulla stazione meteo {name} ({country}): posizione, identificativi e quali dati sono disponibili, da quando e da quali fonti.',
  es: 'Sobre la estación meteorológica {name} ({country}): ubicación, identificadores y qué datos hay disponibles, desde cuándo y de qué fuentes.',
  nl: 'Over het weerstation {name} ({country}): locatie, stationscodes en welke weergegevens sinds wanneer en uit welke bronnen beschikbaar zijn.',
  fr: 'À propos de la station météo {name} ({country}) : emplacement, identifiants et données disponibles, avec leurs périodes et leurs sources.',
  pt: 'Sobre a estação meteorológica {name} ({country}): localização, identificadores e que dados estão disponíveis, desde quando e de que fontes.',
  ru: 'О метеостанции {name} ({country}): расположение, идентификаторы и доступные данные с указанием периодов и источников.'
};

const PLACE_ABOUT_TITLE: Localized = {
  en: 'Location & Nearby Stations',
  de: 'Lage & Wetterstationen in der Nähe',
  it: 'Posizione e stazioni vicine',
  es: 'Ubicación y estaciones cercanas',
  nl: 'Locatie en stations in de buurt',
  fr: 'Emplacement et stations à proximité',
  pt: 'Localização e estações próximas',
  ru: 'Расположение и ближайшие станции'
};

const PLACE_ABOUT_DESCRIPTION: Localized = {
  en: 'About {name} ({country}): location, elevation, timezone and the nearest weather stations.',
  de: 'Über {name} ({country}): Lage, Höhe, Zeitzone und die nächstgelegenen Wetterstationen.',
  it: 'Informazioni su {name} ({country}): posizione, altitudine, fuso orario e stazioni meteo più vicine.',
  es: 'Sobre {name} ({country}): ubicación, altitud, zona horaria y estaciones meteorológicas más cercanas.',
  nl: 'Over {name} ({country}): locatie, hoogte, tijdzone en de dichtstbijzijnde weerstations.',
  fr: 'À propos de {name} ({country}) : emplacement, altitude, fuseau horaire et stations météo les plus proches.',
  pt: 'Sobre {name} ({country}): localização, altitude, fuso horário e estações meteorológicas mais próximas.',
  ru: '{name} ({country}): расположение, высота, часовой пояс и ближайшие метеостанции.'
};

const STATIONS_TITLE: Localized = {
  en: 'Weather Stations Worldwide',
  de: 'Wetterstationen weltweit',
  it: 'Stazioni meteo nel mondo',
  es: 'Estaciones meteorológicas del mundo',
  nl: 'Weerstations wereldwijd',
  fr: 'Stations météo du monde entier',
  pt: 'Estações meteorológicas do mundo',
  ru: 'Метеостанции мира'
};

const STATIONS_DESCRIPTION: Localized = {
  en: 'Discover thousands of weather stations on a map: search by name, country or ID and find those with the longest records.',
  de: 'Entdecken Sie tausende Wetterstationen auf der Karte: Suche nach Name, Land oder ID und Stationen mit den längsten Messreihen.',
  it: 'Scopri migliaia di stazioni meteo sulla mappa: cerca per nome, paese o ID e trova quelle con le serie più lunghe.',
  es: 'Descubre miles de estaciones meteorológicas en el mapa: busca por nombre, país o ID y encuentra las series más largas.',
  nl: 'Ontdek duizenden weerstations op de kaart: zoek op naam, land of ID en vind de langste meetreeksen.',
  fr: 'Découvrez des milliers de stations météo sur la carte : recherchez par nom, pays ou identifiant et trouvez les plus longues séries.',
  pt: 'Descubra milhares de estações meteorológicas no mapa: pesquise por nome, país ou ID e encontre as séries mais longas.',
  ru: 'Тысячи метеостанций на карте: поиск по названию, стране или номеру и станции с самыми длинными рядами наблюдений.'
};

function pick(table: Localized, locale: string): string {
  return table[locale] ?? table[DEFAULT_LOCALE];
}

function fill(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (match, key) => values[key] ?? match);
}

export function pageTitle(...parts: string[]): string {
  return [...parts.filter(Boolean), SITE_NAME].join(' | ');
}

export const appTitle = (locale: string): string => pageTitle(pick(APP_TITLE, locale));
export const appDescription = (locale: string): string => pick(APP_DESCRIPTION, locale);

const TAB_TITLES: Record<Exclude<LocationTab, 'about'>, Localized> = {
  overview: DASHBOARD_TITLE,
  history: HISTORY_TITLE,
  climate: CLIMATE_TITLE,
  'climate-change': CLIMATE_CHANGE_TITLE
};

/** Title of a tab of a station or place page */
export function locationTitle(tab: LocationTab, type: 'station' | 'place', name: string, locale: string): string {
  const about = type === 'station' ? STATION_ABOUT_TITLE : PLACE_ABOUT_TITLE;
  return pageTitle(name, pick(tab === 'about' ? about : TAB_TITLES[tab], locale));
}

/** Description of a tab of a station or place page */
export function locationDescription(
  tab: LocationTab,
  type: 'station' | 'place',
  name: string,
  country: string,
  locale: string
): string {
  const descriptions: Record<LocationTab, Localized> = {
    overview: type === 'station' ? STATION_DESCRIPTION : PLACE_DESCRIPTION,
    history: HISTORY_DESCRIPTION,
    climate: CLIMATE_DESCRIPTION,
    'climate-change': CLIMATE_CHANGE_DESCRIPTION,
    about: type === 'station' ? STATION_ABOUT_DESCRIPTION : PLACE_ABOUT_DESCRIPTION
  };
  return fill(pick(descriptions[tab], locale), { name, country });
}

export const stationsTitle = (locale: string): string => pageTitle(pick(STATIONS_TITLE, locale));
export const stationsDescription = (locale: string): string => pick(STATIONS_DESCRIPTION, locale);

export const mapsTitle = (locale: string): string => pageTitle(pick(MAPS_TITLE, locale));
export const mapsDescription = (locale: string): string => pick(MAPS_DESCRIPTION, locale);

/** Absolute URL for a locale and a path without locale prefix ('' or '/station/10637') */
export const localizedUrl = (locale: string, path: string): string => `${SITE_URL}/${locale}${path || '/'}`;

/**
 * hreflang alternates for a path without locale prefix, including the current
 * language and x-default (the unprefixed URL, which redirects by Accept-Language).
 */
export function alternateLinks(path: string): Array<{ rel: string; hreflang: string; href: string }> {
  return [
    ...SUPPORTED_LOCALES.map((locale) => ({ rel: 'alternate', hreflang: locale, href: localizedUrl(locale, path) })),
    { rel: 'alternate', hreflang: 'x-default', href: `${SITE_URL}${path || '/'}` }
  ];
}
