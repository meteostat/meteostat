<template>
  <div class="container py-4">
    <div class="p-5 mb-4 text-white bg-forest rounded-3">
      <div class="container-fluid py-5">
        <h1 class="display-5 fw-bold">
          {{ t('$title') }}
        </h1>
        <p class="col-md-8 fs-4">
          {{ t('$description') }}
        </p>
      </div>
    </div>

    <div class="container-fluid mb-4">
      <div class="row">
        <div class="col-12 col-md-4 p-4 p-md-5 bg-light border border-white rounded-3">
          <h3 class="mb-4">
            {{ t('$features[0].title') }}
          </h3>
          <p class="text-muted">
            {{ t('$features[0].text') }}
          </p>
        </div>
        <div class="col-12 col-md-4 p-4 p-md-5 bg-light border border-white rounded-3">
          <h3 class="mb-4">
            {{ t('$features[1].title') }}
          </h3>
          <p class="text-muted">
            {{ t('$features[1].text') }}
          </p>
        </div>
        <div class="col-12 col-md-4 p-4 p-md-5 bg-light border border-white rounded-3">
          <h3 class="mb-4">
            {{ t('$features[2].title') }}
          </h3>
          <p class="text-muted">
            {{ t('$features[2].text') }}
          </p>
        </div>
      </div>
    </div>

    <div class="row align-items-md-stretch gy-3 mb-4">
      <div class="col-md-6">
        <div class="h-100 p-5 text-white bg-dark rounded-3">
          <h2>{{ t('$features[3].title') }}</h2>
          <p>{{ t('$features[3].text') }}</p>
          <a href="https://github.com/meteostat" class="btn btn-outline-light" target="_blank" rel="noreferrer">
            <icon :icon="['fab', 'github']" class="me-2" />
            GitHub
          </a>
        </div>
      </div>
      <div class="col-md-6">
        <div class="h-100 p-5 text-white bg-primary rounded-3">
          <h2>{{ t('$features[4].title') }}</h2>
          <p>{{ t('$features[4].text') }}</p>
          <router-link class="btn btn-outline-light btn-lg px-4 me-md-2" to="/docs">
            <icon :icon="['fas', 'code']" class="me-1" />
            {{ t('documentation') }}
          </router-link>
        </div>
      </div>
    </div>

    <div class="p-5 text-white bg-love rounded-3">
      <div class="container-fluid py-3">
        <h2 class="display-6 fw-bold">
          {{ t('$features[5].title') }}
        </h2>
        <p class="col-md-8 fs-4">
          {{ t('$features[5].text') }}
        </p>
        <div class="d-grid gap-2 d-md-flex justify-content-md-start">
          <router-link :to="$lp('/sponsor')" class="btn btn-outline-light btn-lg px-4">
            <icon :icon="['fas', 'heart']" class="me-1" />
            {{ t('becomeSponsor') }}
          </router-link>
          <a class="btn btn-outline-light border-0 btn-lg px-4 me-md-2" href="#contributors">
            <icon :icon="['fas', 'user-friends']" class="me-1" />
            {{ t('contributors') }}
          </a>
        </div>
      </div>
    </div>
  </div>

  <section id="christian">
    <div class="container col-xxl-8 px-4">
      <div class="row align-items-center g-5 py-5">
        <div class="col-10 col-sm-8 col-lg-6 align-items-center">
          <img
            src="/assets/images/cla.jpg"
            class="d-block mx-lg-auto img-fluid rounded shadow"
            alt="Christian Lamprecht"
            width="400"
            height="400"
            loading="lazy"
          />
        </div>
        <div class="col-lg-6">
          <h2 class="display-5 fw-bold lh-1 mb-4">
            {{ t('meetChristian') }}
          </h2>
          <figure>
            <blockquote class="blockquote fst-italic">"{{ t('$quote') }}"</blockquote>
            <figcaption class="blockquote-footer text-end mt-3">Christian Lamprecht, {{ t('$cTitle') }}</figcaption>
          </figure>
          <div class="d-flex mt-3">
            <a
              class="btn btn-primary btn-sm me-1"
              href="https://www.linkedin.com/in/clampr/"
              target="_blank"
              rel="noreferrer"
            >
              <icon :icon="['fab', 'linkedin']" class="me-sm-1" />
              <span class="d-none d-sm-inline"> LinkedIn </span>
            </a>
            <a class="btn btn-dark btn-sm me-2" href="https://github.com/clampr" target="_blank" rel="noreferrer">
              <icon :icon="['fab', 'github']" class="me-sm-1" />
              <span class="d-none d-sm-inline"> GitHub </span>
            </a>
            <router-link class="btn btn-danger btn-sm" :to="$lp('/sponsor')">
              <icon :icon="['fas', 'heart']" class="me-1" />
              {{ t('sponsor') }}
            </router-link>
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- Contributors -->
  <section id="contributors" class="bg-light py-5">
    <div class="container">
      <div class="text-center mb-5">
        <h2 class="display-6 fw-bold">
          {{ t('contributors') }}
        </h2>
        <p class="lead text-muted col-lg-8 mx-auto mb-0">
          {{ t('$contributorsText') }}
        </p>
      </div>
      <div class="row row-cols-2 row-cols-sm-3 row-cols-md-5 g-4 justify-content-center">
        <div v-for="login in contributors" :key="login" class="col">
          <a
            :href="`https://github.com/${login}`"
            class="contributor d-block text-center text-decoration-none"
            target="_blank"
            rel="noreferrer nofollow"
          >
            <img
              :src="`https://github.com/${login}.png?size=192`"
              :alt="login"
              class="contributor-avatar rounded-circle mb-3"
              width="96"
              height="96"
              loading="lazy"
            />
            <span class="d-block fw-semibold text-dark text-truncate">@{{ login }}</span>
          </a>
        </div>
      </div>
      <div class="text-center mt-5">
        <a class="btn btn-dark btn-lg" href="https://github.com/meteostat" target="_blank" rel="noreferrer">
          <icon :icon="['fab', 'github']" class="me-2" />
          {{ t('contributeOnGithub') }}
        </a>
      </div>
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent } from 'vue';
import { useI18n } from 'vue-i18n';
import { useHead } from '@unhead/vue';

export default defineComponent({
  name: 'About',

  setup(): Record<string, any> {
    const { t } = useI18n();

    useHead({
      title: `${t('$meta.title')} | Meteostat`,
      meta: [
        {
          name: 'description',
          content: t('$meta.description')
        }
      ]
    });

    // Top 10 human contributors across all non-fork repos of github.com/meteostat (by commit count, ties alphabetical)
    const contributors = [
      'clampr',
      'mrsjuli',
      'rfoel',
      'twilightDD',
      'Kkoile',
      'amotl',
      'ghostrider',
      'GrahamHallEvergreen',
      'ida',
      'Kugeleis'
    ];

    return { t, contributors };
  }
});
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

.bg-forest {
  background:
    linear-gradient(rgba(0, 0, 0, 0.3), rgba(0, 0, 0, 0.3)), url(/assets/images/hero-forest.jpg);
  background-size: cover;
}

.bg-love {
  background: linear-gradient(to right, #cc2b5e, #753a88);
}

.contributor {
  .contributor-avatar {
    background: $white;
    box-shadow:
      0 0 0 4px $white,
      $box-shadow-sm;
    transition:
      transform 0.2s ease,
      box-shadow 0.2s ease;
  }

  &:hover .contributor-avatar {
    transform: scale(1.06);
    box-shadow:
      0 0 0 4px $primary,
      $box-shadow;
  }
}
</style>

<i18n>
{
  "en": {
    "$meta": {
      "title": "About",
      "description": "Meteostat is one of the largest providers of open weather and climate data."
    },
    "$title": "The Weather's Record Keeper",
    "$description": "Meteostat is one of the largest providers of open weather and climate data. The platform provides access to long-term time series of thousands of weather stations.",
    "$features": [
      {
        "title": "Imagine a Search Engine for Weather Data",
        "text": "Meteostat processes data from various public sources. This allows both developers and end users to access weather and climate data through a single interface. Think of it as a gateway to meteorological data that puts user experience first."
      },
      {
        "title": "Real Observations and Common Standards",
        "text": "Our weather stations meet the World Meteorological Organization's criteria for location and observation methods. Also, Meteostat is one of the few sources that focus on real observations instead of supra-regional models."
      },
      {
        "title": "Weather Is Common Property",
        "text": "Meteorological data should not be reserved for those who can afford it. Meteostat democratizes weather and climate data by providing open and free access to its archive. As the climate keeps changing, transparency is more important than ever."
      },
      {
        "title": "Open Source",
        "text": "Meteostat supports both open source and open data. Most of the code that powers Meteostat is available under the MIT license. Help us make Meteostat even better or build your own projects on top of it."
      },
      {
        "title": "Get Creative",
        "text": "Integrate Meteostat data into your products, applications and workflows. Thanks to our open data policy, Meteostat is an ideal data source for research and educational projects."
      },
      {
        "title": "Show Your Love or Get Involved",
        "text": "We believe in open weather and climate data, but we need your help to continue our mission. Your contribution helps both Meteostat and the initiatives building on it move forward. Thank you!"
      }
    ],
    "meetChristian": "Meet Christian.",
    "$quote": "Running an open source project can be challenging. You are always short on resources of all kinds – especially time and money. It is our passion for weather and climate that keeps us going. Meteostat is only possible thanks to dozens of generous backers and contributors who keep supporting the project. Thank you all!",
    "$cTitle": "Founder & Maintainer",
    "contributors": "Contributors",
    "$contributorsText": "The talented developers who are building Meteostat and its interfaces.",
    "contributeOnGithub": "Contribute on GitHub"
  },
  "de": {
    "$meta": {
      "title": "Über uns",
      "description": "Meteostat ist einer der größten Anbieter von offenen Wetter- und Klimadaten."
    },
    "$title": "Wetterrückblick und Klimadaten",
    "$description": "Meteostat ist einer der größten Anbieter offener Wetter- und Klimadaten. Die Plattform bietet Zugang zu langjährigen Zeitreihen tausender Wetterstationen.",
    "$features": [
      {
        "title": "Eine Suchmaschine für Wetterdaten",
        "text": "Meteostat verarbeitet Daten aus verschiedenen öffentlichen Quellen. So können Entwickler und Endnutzer über eine einzige Schnittstelle auf Wetter- und Klimadaten zugreifen. Die Benutzerfreundlichkeit steht dabei im Vordergrund."
      },
      {
        "title": "Echte Beobachtungen und einheitliche Standards",
        "text": "Unsere Wetterstationen erfüllen die Kriterien der Weltorganisation für Meteorologie in Bezug auf Standort und Beobachtungsmethoden. Außerdem ist Meteostat eine der wenigen Quellen, die auf echte Beobachtungsdaten statt auf überregionale Modelle setzen."
      },
      {
        "title": "Das Wetter ist ein Gemeingut",
        "text": "Meteorologische Daten sollten nicht nur denjenigen vorbehalten sein, die sie sich leisten können. Meteostat demokratisiert Wetter- und Klimadaten, indem es offenen und kostenlosen Zugang zu seinem Archiv bietet. Angesichts des Klimawandels ist Transparenz wichtiger denn je."
      },
      {
        "title": "Open Source",
        "text": "Meteostat steht für Open Source und Open Data. Der Großteil des Codes hinter Meteostat ist unter der MIT-Lizenz verfügbar. Helfen Sie uns, Meteostat noch besser zu machen, oder bauen Sie eigene Projekte darauf auf."
      },
      {
        "title": "Werden Sie kreativ",
        "text": "Integrieren Sie Meteostat-Daten in Ihre Produkte, Anwendungen und Arbeitsabläufe. Dank unserer offenen Datenpolitik ist Meteostat eine ideale Datenquelle für Forschungs- und Bildungsprojekte."
      },
      {
        "title": "Unterstützen Sie Meteostat",
        "text": "Wir glauben an offene Wetter- und Klimadaten, brauchen aber Ihre Hilfe, um unsere Mission fortzusetzen. Ihr Beitrag hilft Meteostat und allen darauf aufbauenden Initiativen, sich weiterzuentwickeln. Vielen Dank!"
      }
    ],
    "meetChristian": "Das ist Christian.",
    "$quote": "Ein Open-Source-Projekt zu betreiben, kann eine Herausforderung sein. Es mangelt immer an Ressourcen aller Art – vor allem an Zeit und Geld. Unsere Leidenschaft für Wetter und Klima hält uns am Laufen. Meteostat ist nur dank Dutzender großzügiger Förderer und Mitwirkender möglich, die das Projekt unterstützen. Vielen Dank an Sie alle!",
    "$cTitle": "Gründer & Geschäftsführer",
    "contributors": "Mitwirkende",
    "$contributorsText": "Die engagierten Entwickler, die Meteostat und seine Schnittstellen programmieren und unterhalten.",
    "contributeOnGithub": "Auf GitHub mitwirken"
  },
  "it": {
    "$meta": {
      "title": "Chi siamo",
      "description": "Meteostat è uno dei maggiori fornitori di dati meteo e climatici aperti."
    },
    "$title": "L'archivio del meteo",
    "$description": "Meteostat è uno dei maggiori fornitori di dati meteo e climatici aperti. La piattaforma offre l'accesso a serie temporali pluriennali di migliaia di stazioni meteo.",
    "$features": [
      {
        "title": "Un motore di ricerca per i dati meteo",
        "text": "Meteostat elabora dati provenienti da diverse fonti pubbliche. In questo modo sviluppatori e utenti finali possono accedere ai dati meteo e climatici tramite un'unica interfaccia. Pensalo come una porta d'accesso ai dati meteorologici che mette al primo posto l'esperienza dell'utente."
      },
      {
        "title": "Osservazioni reali e standard comuni",
        "text": "Le nostre stazioni meteo soddisfano i criteri dell'Organizzazione meteorologica mondiale per ubicazione e metodi di osservazione. Inoltre, Meteostat è una delle poche fonti che si basano su osservazioni reali invece che su modelli sovraregionali."
      },
      {
        "title": "Il meteo è un bene comune",
        "text": "I dati meteorologici non dovrebbero essere riservati a chi può permetterseli. Meteostat democratizza i dati meteo e climatici offrendo un accesso aperto e gratuito al proprio archivio. Con il clima che continua a cambiare, la trasparenza è più importante che mai."
      },
      {
        "title": "Open source",
        "text": "Meteostat sostiene sia l'open source che gli open data. Gran parte del codice di Meteostat è disponibile con licenza MIT. Aiutaci a migliorare Meteostat o crea i tuoi progetti partendo da esso."
      },
      {
        "title": "Dai spazio alla creatività",
        "text": "Integra i dati di Meteostat nei tuoi prodotti, applicazioni e flussi di lavoro. Grazie alla nostra politica di dati aperti, Meteostat è una fonte ideale per progetti di ricerca e didattici."
      },
      {
        "title": "Sostienici o partecipa",
        "text": "Crediamo nei dati meteo e climatici aperti, ma abbiamo bisogno del tuo aiuto per portare avanti la nostra missione. Il tuo contributo aiuta Meteostat e le iniziative che si basano su di esso a crescere. Grazie!"
      }
    ],
    "meetChristian": "Incontra Christian.",
    "$quote": "Gestire un progetto open source può essere impegnativo. Si è sempre a corto di risorse di ogni tipo, soprattutto tempo e denaro. È la nostra passione per il meteo e il clima a farci andare avanti. Meteostat esiste solo grazie a decine di generosi sostenitori e collaboratori che continuano a supportare il progetto. Grazie a tutti!",
    "$cTitle": "Fondatore e sviluppatore",
    "contributors": "Contributori",
    "$contributorsText": "I talentuosi sviluppatori che stanno costruendo Meteostat e le sue interfacce.",
    "contributeOnGithub": "Contribuisci su GitHub"
  },
  "es": {
    "$meta": {
      "title": "Acerca de",
      "description": "Meteostat es uno de los mayores proveedores de datos meteorológicos y climáticos abiertos."
    },
    "$title": "El archivo del tiempo",
    "$description": "Meteostat es uno de los mayores proveedores de datos meteorológicos y climáticos abiertos. La plataforma ofrece acceso a series temporales de largo plazo de miles de estaciones meteorológicas.",
    "$features": [
      {
        "title": "Un buscador de datos meteorológicos",
        "text": "Meteostat procesa datos de diversas fuentes públicas. Así, tanto desarrolladores como usuarios finales pueden acceder a datos meteorológicos y climáticos a través de una única interfaz. Piensa en ello como una puerta de acceso a los datos meteorológicos que da prioridad a la experiencia del usuario."
      },
      {
        "title": "Observaciones reales y estándares comunes",
        "text": "Nuestras estaciones meteorológicas cumplen los criterios de la Organización Meteorológica Mundial en cuanto a ubicación y métodos de observación. Además, Meteostat es una de las pocas fuentes que se basan en observaciones reales en lugar de modelos suprarregionales."
      },
      {
        "title": "El tiempo es un bien común",
        "text": "Los datos meteorológicos no deberían estar reservados a quienes pueden pagarlos. Meteostat democratiza los datos meteorológicos y climáticos ofreciendo acceso abierto y gratuito a su archivo. Con un clima en constante cambio, la transparencia es más importante que nunca."
      },
      {
        "title": "Código abierto",
        "text": "Meteostat apuesta por el código abierto y los datos abiertos. La mayor parte del código de Meteostat está disponible bajo la licencia MIT. Ayúdanos a mejorar Meteostat o crea tus propios proyectos a partir de él."
      },
      {
        "title": "Da rienda suelta a tu creatividad",
        "text": "Integra los datos de Meteostat en tus productos, aplicaciones y flujos de trabajo. Gracias a nuestra política de datos abiertos, Meteostat es una fuente de datos ideal para proyectos de investigación y educativos."
      },
      {
        "title": "Apóyanos o participa",
        "text": "Creemos en los datos meteorológicos y climáticos abiertos, pero necesitamos tu ayuda para continuar con nuestra misión. Tu contribución ayuda a Meteostat y a las iniciativas basadas en él a seguir avanzando. ¡Gracias!"
      }
    ],
    "meetChristian": "Conoce a Christian.",
    "$quote": "Llevar un proyecto de código abierto puede ser todo un reto. Siempre faltan recursos de todo tipo, sobre todo tiempo y dinero. Lo que nos impulsa es nuestra pasión por el tiempo y el clima. Meteostat solo es posible gracias a decenas de generosos mecenas y colaboradores que siguen apoyando el proyecto. ¡Gracias a todos!",
    "$cTitle": "Fundador y desarrollador",
    "contributors": "Colaboradores",
    "$contributorsText": "Los talentosos desarrolladores que están construyendo Meteostat y sus interfaces.",
    "contributeOnGithub": "Contribuir en GitHub"
  },
  "nl": {
    "$meta": {
      "title": "Over ons",
      "description": "Meteostat is een van de grootste aanbieders van open weer- en klimaatgegevens."
    },
    "$title": "Het geheugen van het weer",
    "$description": "Meteostat is een van de grootste aanbieders van open weer- en klimaatgegevens. Het platform biedt toegang tot langjarige tijdreeksen van duizenden weerstations.",
    "$features": [
      {
        "title": "Een zoekmachine voor weerdata",
        "text": "Meteostat verwerkt gegevens uit verschillende openbare bronnen. Zo hebben zowel ontwikkelaars als eindgebruikers via één interface toegang tot weer- en klimaatgegevens. Zie het als een toegangspoort tot meteorologische gegevens waarbij gebruiksgemak voorop staat."
      },
      {
        "title": "Echte waarnemingen en gemeenschappelijke standaarden",
        "text": "Onze weerstations voldoen aan de criteria van de Wereld Meteorologische Organisatie voor locatie en waarnemingsmethoden. Bovendien is Meteostat een van de weinige bronnen die uitgaan van echte waarnemingen in plaats van bovenregionale modellen."
      },
      {
        "title": "Het weer is van iedereen",
        "text": "Meteorologische gegevens zouden niet alleen beschikbaar moeten zijn voor wie ervoor kan betalen. Meteostat democratiseert weer- en klimaatgegevens door open en gratis toegang tot zijn archief te bieden. Nu het klimaat blijft veranderen, is transparantie belangrijker dan ooit."
      },
      {
        "title": "Open source",
        "text": "Meteostat staat voor open source én open data. Het grootste deel van de code achter Meteostat is beschikbaar onder de MIT-licentie. Help ons Meteostat nog beter te maken of bouw er je eigen projecten op."
      },
      {
        "title": "Ga creatief aan de slag",
        "text": "Integreer Meteostat-gegevens in je producten, applicaties en workflows. Dankzij ons opendatabeleid is Meteostat een ideale gegevensbron voor onderzoeks- en onderwijsprojecten."
      },
      {
        "title": "Steun ons of doe mee",
        "text": "Wij geloven in open weer- en klimaatgegevens, maar we hebben jouw hulp nodig om onze missie voort te zetten. Jouw bijdrage helpt Meteostat en de initiatieven die erop voortbouwen vooruit. Bedankt!"
      }
    ],
    "meetChristian": "Ontmoet Christian.",
    "$quote": "Een opensourceproject runnen kan een uitdaging zijn. Je komt altijd middelen tekort – vooral tijd en geld. Onze passie voor weer en klimaat houdt ons gaande. Meteostat is alleen mogelijk dankzij tientallen gulle supporters en bijdragers die het project blijven steunen. Bedankt allemaal!",
    "$cTitle": "Oprichter & ontwikkelaar",
    "contributors": "Bijdragers",
    "$contributorsText": "De getalenteerde ontwikkelaars die Meteostat en zijn interfaces bouwen.",
    "contributeOnGithub": "Bijdragen op GitHub"
  },
  "fr": {
    "$meta": {
      "title": "À propos",
      "description": "Meteostat est l'un des plus grands fournisseurs de données météorologiques et climatiques ouvertes."
    },
    "$title": "La mémoire de la météo",
    "$description": "Meteostat est l'un des plus grands fournisseurs de données météorologiques et climatiques ouvertes. La plateforme donne accès à des séries temporelles longues de milliers de stations météo.",
    "$features": [
      {
        "title": "Un moteur de recherche pour les données météo",
        "text": "Meteostat traite des données provenant de diverses sources publiques. Les développeurs comme les utilisateurs finaux peuvent ainsi accéder aux données météorologiques et climatiques via une interface unique. Voyez-le comme une porte d'entrée vers les données météorologiques qui place l'expérience utilisateur au premier plan."
      },
      {
        "title": "Des observations réelles et des normes communes",
        "text": "Nos stations météo répondent aux critères de l'Organisation météorologique mondiale en matière d'emplacement et de méthodes d'observation. De plus, Meteostat est l'une des rares sources à s'appuyer sur des observations réelles plutôt que sur des modèles suprarégionaux."
      },
      {
        "title": "La météo est un bien commun",
        "text": "Les données météorologiques ne devraient pas être réservées à ceux qui peuvent se les offrir. Meteostat démocratise les données météorologiques et climatiques en offrant un accès libre et gratuit à ses archives. Alors que le climat ne cesse d'évoluer, la transparence est plus importante que jamais."
      },
      {
        "title": "Open source",
        "text": "Meteostat soutient à la fois l'open source et l'open data. La majeure partie du code de Meteostat est disponible sous licence MIT. Aidez-nous à améliorer Meteostat ou développez vos propres projets à partir de celui-ci."
      },
      {
        "title": "Laissez libre cours à votre créativité",
        "text": "Intégrez les données de Meteostat dans vos produits, applications et flux de travail. Grâce à notre politique de données ouvertes, Meteostat est une source de données idéale pour les projets de recherche et d'enseignement."
      },
      {
        "title": "Soutenez-nous ou participez",
        "text": "Nous croyons aux données météorologiques et climatiques ouvertes, mais nous avons besoin de votre aide pour poursuivre notre mission. Votre contribution aide Meteostat et les initiatives qui s'appuient sur lui à aller de l'avant. Merci !"
      }
    ],
    "meetChristian": "Rencontrez Christian.",
    "$quote": "Gérer un projet open source peut être un défi. On manque toujours de ressources de toutes sortes, surtout de temps et d'argent. C'est notre passion pour la météo et le climat qui nous fait avancer. Meteostat n'existe que grâce à des dizaines de généreux mécènes et contributeurs qui continuent de soutenir le projet. Merci à vous tous !",
    "$cTitle": "Fondateur et Mainteneur",
    "contributors": "Contributeurs",
    "$contributorsText": "Les développeurs talentueux qui construisent Meteostat et ses interfaces.",
    "contributeOnGithub": "Contribuer sur GitHub"
  },
  "pt": {
    "$meta": {
      "title": "Sobre",
      "description": "O Meteostat é um dos maiores fornecedores de dados climáticos e meteorológicos abertos."
    },
    "$title": "O arquivo do tempo",
    "$description": "O Meteostat é um dos maiores fornecedores de dados meteorológicos e climáticos abertos. A plataforma dá acesso a séries temporais longas de milhares de estações meteorológicas.",
    "$features": [
      {
        "title": "Um motor de pesquisa para dados meteorológicos",
        "text": "O Meteostat processa dados de várias fontes públicas. Assim, tanto programadores como utilizadores finais podem aceder a dados meteorológicos e climáticos através de uma única interface. Pense nele como uma porta de entrada para dados meteorológicos que coloca a experiência do utilizador em primeiro lugar."
      },
      {
        "title": "Observações reais e normas comuns",
        "text": "As nossas estações meteorológicas cumprem os critérios da Organização Meteorológica Mundial quanto à localização e aos métodos de observação. Além disso, o Meteostat é uma das poucas fontes que se baseiam em observações reais em vez de modelos supra-regionais."
      },
      {
        "title": "O tempo é um bem comum",
        "text": "Os dados meteorológicos não devem estar reservados a quem os pode pagar. O Meteostat democratiza os dados meteorológicos e climáticos ao oferecer acesso aberto e gratuito ao seu arquivo. Com o clima em constante mudança, a transparência é mais importante do que nunca."
      },
      {
        "title": "Código aberto",
        "text": "O Meteostat apoia tanto o código aberto como os dados abertos. A maior parte do código do Meteostat está disponível sob a licença MIT. Ajude-nos a melhorar o Meteostat ou crie os seus próprios projetos a partir dele."
      },
      {
        "title": "Dê asas à criatividade",
        "text": "Integre os dados do Meteostat nos seus produtos, aplicações e fluxos de trabalho. Graças à nossa política de dados abertos, o Meteostat é uma fonte de dados ideal para projetos de investigação e educação."
      },
      {
        "title": "Apoie-nos ou participe",
        "text": "Acreditamos em dados meteorológicos e climáticos abertos, mas precisamos da sua ajuda para continuar a nossa missão. O seu contributo ajuda o Meteostat e as iniciativas que nele se baseiam a avançar. Obrigado!"
      }
    ],
    "meetChristian": "Conheça o Christian.",
    "$quote": "Gerir um projeto de código aberto pode ser um desafio. Faltam sempre recursos de todo o tipo, sobretudo tempo e dinheiro. É a nossa paixão pelo tempo e pelo clima que nos faz continuar. O Meteostat só é possível graças a dezenas de apoiantes e contribuidores generosos que continuam a apoiar o projeto. Obrigado a todos!",
    "$cTitle": "Fundador e programador",
    "contributors": "Contribuidores",
    "$contributorsText": "Os talentosos programadores que estão a construir o Meteostat e as suas interfaces.",
    "contributeOnGithub": "Contribuir no GitHub"
  },
  "ru": {
    "$meta": {
      "title": "О проекте",
      "description": "Meteostat — один из крупнейших поставщиков открытых данных о погоде и климате."
    },
    "$title": "Летопись погоды",
    "$description": "Meteostat — один из крупнейших поставщиков открытых данных о погоде и климате. Платформа предоставляет доступ к многолетним временным рядам тысяч метеостанций.",
    "$features": [
      {
        "title": "Поисковая система для данных о погоде",
        "text": "Meteostat обрабатывает данные из различных открытых источников. Благодаря этому разработчики и обычные пользователи получают доступ к данным о погоде и климате через единый интерфейс. Это своего рода шлюз к метеорологическим данным, в котором главное — удобство пользователя."
      },
      {
        "title": "Реальные наблюдения и общие стандарты",
        "text": "Наши метеостанции соответствуют критериям Всемирной метеорологической организации по размещению и методам наблюдений. Кроме того, Meteostat — один из немногих источников, которые опираются на реальные наблюдения, а не на надрегиональные модели."
      },
      {
        "title": "Погода — общее достояние",
        "text": "Метеорологические данные не должны быть доступны только тем, кто может за них заплатить. Meteostat делает данные о погоде и климате общедоступными, предоставляя открытый и бесплатный доступ к своему архиву. В условиях меняющегося климата прозрачность важна как никогда."
      },
      {
        "title": "Открытый исходный код",
        "text": "Meteostat поддерживает как открытый код, так и открытые данные. Большая часть кода Meteostat доступна по лицензии MIT. Помогите нам сделать Meteostat ещё лучше или создайте на его основе собственные проекты."
      },
      {
        "title": "Творите",
        "text": "Интегрируйте данные Meteostat в свои продукты, приложения и рабочие процессы. Благодаря нашей политике открытых данных Meteostat — идеальный источник данных для исследовательских и образовательных проектов."
      },
      {
        "title": "Поддержите нас или присоединяйтесь",
        "text": "Мы верим в открытые данные о погоде и климате, но нам нужна ваша помощь, чтобы продолжать нашу миссию. Ваш вклад помогает развиваться и Meteostat, и проектам, построенным на его основе. Спасибо!"
      }
    ],
    "meetChristian": "Познакомьтесь с Кристианом.",
    "$quote": "Вести проект с открытым исходным кодом непросто. Всегда не хватает ресурсов — особенно времени и денег. Нас движет страсть к погоде и климату. Meteostat существует только благодаря десяткам щедрых спонсоров и участников, которые продолжают поддерживать проект. Спасибо всем вам!",
    "$cTitle": "Основатель и разработчик",
    "contributors": "Участники",
    "$contributorsText": "Талантливые разработчики, которые создают Meteostat и его интерфейсы.",
    "contributeOnGithub": "Участвовать на GitHub"
  }
}
</i18n>
