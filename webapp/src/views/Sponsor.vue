<template>
  <div class="sponsor-page">
    <!-- Hero -->
    <section class="sp-hero">
      <div class="sp-hero-inner">
        <div>
          <span class="sp-eyebrow">
            <icon :icon="['fas', 'heart']" class="me-1" />
            {{ t('eyebrow') }}
          </span>
          <h1>{{ t('$title') }}</h1>
          <p class="sp-lead">{{ t('$description') }}</p>
          <div class="sp-actions">
            <a :href="links.github" class="btn sp-btn sp-btn-github" target="_blank" rel="noreferrer">
              <icon :icon="['fab', 'github']" />
              GitHub Sponsors
            </a>
            <a :href="links.patreon" class="btn sp-btn sp-btn-patreon" target="_blank" rel="noreferrer">
              <icon :icon="['fab', 'patreon']" />
              Patreon
            </a>
          </div>
        </div>
        <img src="/assets/images/illustration-community.svg" class="sp-hero-art" width="700" height="350" alt="" />
      </div>
    </section>

    <!-- Why sponsor -->
    <section class="sp-section">
      <div class="sp-heading">
        <h2>{{ t('whyTitle') }}</h2>
        <p>{{ t('$whyText') }}</p>
      </div>
      <div class="sp-stats">
        <div v-for="stat in reach" :key="stat.key" class="sp-stat">
          <span class="sp-stat-value">{{ stat.value }}</span>
          <span class="sp-stat-label">{{ t(`$reach.${stat.key}`) }}</span>
        </div>
      </div>
      <p class="sp-note text-end">{{ t('$asOf', { date: asOf }) }}</p>
      <research-marquee class="sp-research" />
    </section>

    <!-- Tiers -->
    <section id="online" class="sp-section">
      <div class="sp-heading">
        <h2>{{ t('tiersTitle') }}</h2>
        <p>{{ t('$tiersText') }}</p>
      </div>
      <div class="sp-tiers">
        <div v-for="tier in tiers" :key="tier.id" :class="`sp-tier sp-tier--${tier.id}`">
          <span class="sp-tier-name">
            <span class="sp-dot" />
            {{ t(tier.id) }}
          </span>
          <p class="sp-tier-price">
            {{ tier.price }}
            <small>{{ t('perMonth') }}</small>
          </p>
          <ul class="sp-perks">
            <li v-for="perk in tier.perks" :key="perk.key">
              <icon :icon="['fas', 'check']" class="sp-perk-icon" />
              <span>{{ t(perk.key, { tier: perk.tier ? t(perk.tier) : '' }) }}</span>
            </li>
          </ul>
          <div class="sp-tier-actions">
            <a :href="tier.links.github" class="btn sp-btn sp-btn-sm sp-btn-github" target="_blank" rel="noreferrer">
              <icon :icon="['fab', 'github']" />
              GitHub
            </a>
            <a :href="tier.links.patreon" class="btn sp-btn sp-btn-sm sp-btn-patreon" target="_blank" rel="noreferrer">
              <icon :icon="['fab', 'patreon']" />
              Patreon
            </a>
          </div>
        </div>
      </div>
      <div class="sp-cta">
        <p>
          <icon :icon="['fas', 'circle-info']" class="me-2" />
          {{ t('$oneTime') }}
        </p>
      </div>
    </section>

    <!-- PayPal and bank transfer -->
    <section class="sp-section">
      <div class="sp-heading">
        <h2>{{ t('otherTitle') }}</h2>
        <p>{{ t('$otherText') }}</p>
      </div>
      <div class="sp-other">
        <div class="sp-card">
          <span class="sp-card-icon sp-card-icon--paypal"><icon :icon="['fab', 'paypal']" /></span>
          <h3>PayPal</h3>
          <p>{{ t('$paypalText') }}</p>
          <a :href="links.paypal" class="btn sp-btn sp-btn-paypal align-self-start" target="_blank" rel="noreferrer">
            <icon :icon="['fab', 'paypal']" />
            PayPal
            <icon :icon="['fas', 'arrow-right']" />
          </a>
        </div>
        <div id="bank" class="sp-card">
          <span class="sp-card-icon"><icon :icon="['fas', 'hand-holding-usd']" /></span>
          <h3>{{ t('bank') }}</h3>
          <p>{{ t('$bankText') }}</p>
          <div class="sp-bank">
            <copy-input>
              <div class="form-floating">
                <input id="recipient" type="text" class="form-control bg-white" :value="transfer.recipient" readonly />
                <label for="recipient">{{ t('recipient') }}</label>
              </div>
            </copy-input>
            <copy-input>
              <div class="form-floating">
                <input id="iban" type="text" class="form-control bg-white" :value="transfer.iban" readonly />
                <label for="iban">{{ t('iban') }}</label>
              </div>
            </copy-input>
            <copy-input>
              <div class="form-floating">
                <input id="bic" type="text" class="form-control bg-white" :value="transfer.bic" readonly />
                <label for="bic">{{ t('bic') }}</label>
              </div>
            </copy-input>
          </div>
        </div>
      </div>
      <p class="sp-note text-center mt-4">
        <icon :icon="['fas', 'heart']" class="sp-chip-heart me-1" />
        <i18n-t keypath="$listedNote" tag="span">
          <template #contact>
            <router-link :to="$lp('/support')">{{ t('contactUs') }}</router-link>
          </template>
        </i18n-t>
      </p>
    </section>

    <!-- Sponsors -->
    <section id="sponsors" class="sp-section">
      <div class="sp-wall">
        <div class="sp-heading sp-heading--center">
          <h2>{{ t('sponsorsTitle') }}</h2>
          <p>{{ t('$sponsorsText') }}</p>
        </div>

        <div class="sp-group">
          <span class="sp-group-title sp-tier--gold"><span class="sp-dot" />{{ t('gold') }}</span>
          <div class="sp-logos">
            <component
              :is="sponsor.url ? 'a' : 'span'"
              v-for="sponsor in groups.gold"
              :key="sponsor.id"
              :href="sponsor.url"
              :target="sponsor.url ? '_blank' : undefined"
              :rel="sponsor.url ? 'noreferrer sponsored' : undefined"
              :title="sponsor.name"
              class="sp-logo sp-logo--gold"
            >
              <img v-if="sponsorLogo(sponsor)" :src="sponsorLogo(sponsor)" :alt="sponsor.name" loading="lazy" />
              <span v-else class="sp-logo-name">{{ sponsor.name }}</span>
            </component>
            <router-link :to="{ hash: '#online' }" class="sp-logo sp-logo--gold sp-logo--empty">
              <icon :icon="['fas', 'plus']" />
              {{ t('yourLogo') }}
            </router-link>
          </div>
        </div>

        <div v-if="groups.silver.length" class="sp-group">
          <span class="sp-group-title sp-tier--silver"><span class="sp-dot" />{{ t('silver') }}</span>
          <div class="sp-logos">
            <component
              :is="sponsor.url ? 'a' : 'span'"
              v-for="sponsor in groups.silver"
              :key="sponsor.id"
              :href="sponsor.url"
              :target="sponsor.url ? '_blank' : undefined"
              :rel="sponsor.url ? 'noreferrer sponsored' : undefined"
              :title="sponsor.name"
              class="sp-logo"
            >
              <img v-if="sponsorLogo(sponsor)" :src="sponsorLogo(sponsor)" :alt="sponsor.name" loading="lazy" />
              <span v-else class="sp-logo-name">{{ sponsor.name }}</span>
            </component>
          </div>
        </div>

        <template v-for="group in nameGroups" :key="group.id">
          <div v-if="group.sponsors.length" class="sp-group">
            <span :class="`sp-group-title sp-tier--${group.id}`"><span class="sp-dot" />{{ t(group.id) }}</span>
            <div class="sp-chips">
              <component
                :is="sponsor.url ? 'a' : 'span'"
                v-for="sponsor in group.sponsors"
                :key="sponsor.id"
                :href="sponsor.url"
                :target="sponsor.url ? '_blank' : undefined"
                :rel="sponsor.url ? 'noreferrer nofollow' : undefined"
                class="sp-chip"
              >
                <img v-if="sponsor.avatar" :src="sponsor.avatar" alt="" loading="lazy" />
                <icon v-else :icon="['fas', 'heart']" class="sp-chip-heart" />
                {{ sponsor.name }}
              </component>
            </div>
          </div>
        </template>
      </div>
    </section>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from 'vue';
import { useI18n } from 'vue-i18n';
import { useHead } from '@unhead/vue';
import CopyInput from '~/components/CopyInput.vue';
import ResearchMarquee from '~/components/ResearchMarquee.vue';
import { REACH, SPONSOR_LINKS, TIERS, sponsorLogo, tierLink } from '~/sponsors';
import { sponsorGroups } from '~/sponsors/data';

/** Perks per tier: i18n key, and the lower tier for "Everything in {tier}" */
const PERKS: Record<string, { key: string; tier?: string }[]> = {
  bronze: [{ key: 'perkName' }],
  silver: [{ key: 'everythingIn', tier: 'bronze' }, { key: 'perkLogo' }, { key: 'perkReadme' }],
  gold: [{ key: 'everythingIn', tier: 'silver' }, { key: 'perkHome' }, { key: 'perkFooter' }]
};

export default defineComponent({
  name: 'SponsorPage',

  components: { CopyInput, ResearchMarquee },

  setup(): Record<string, any> {
    const { t, locale } = useI18n();

    useHead({
      title: `${t('$meta.title')} | Meteostat`,
      meta: [
        {
          name: 'description',
          content: t('$meta.description')
        }
      ]
    });

    const tiers = computed(() => {
      const currency = new Intl.NumberFormat(locale.value, {
        style: 'currency',
        currency: 'USD',
        maximumFractionDigits: 0
      });
      // Lowest tier first
      return [...TIERS].reverse().map((tier) => ({
        ...tier,
        price: currency.format(tier.amount),
        perks: PERKS[tier.id],
        links: { github: tierLink('github', tier), patreon: tierLink('patreon', tier) }
      }));
    });

    const reach = computed(() => {
      const compact = new Intl.NumberFormat(locale.value, { notation: 'compact', maximumFractionDigits: 0 });
      return (['downloads', 'visitors', 'stars', 'apiUsers', 'requests'] as const).map((key) => ({
        key,
        value: `${compact.format(REACH[key])}+`
      }));
    });

    const asOf = computed(() =>
      new Intl.DateTimeFormat(locale.value, { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(
        new Date(REACH.asOf)
      )
    );

    const nameGroups = [
      { id: 'bronze', sponsors: sponsorGroups.bronze },
      { id: 'backers', sponsors: sponsorGroups.backer }
    ];

    const transfer = {
      recipient: 'Christian Lamprecht',
      iban: 'DE76 1001 1001 2621 1459 29',
      bic: 'NTSBDEB1XXX'
    };

    return {
      t,
      links: SPONSOR_LINKS,
      tiers,
      reach,
      asOf,
      groups: sponsorGroups,
      nameGroups,
      transfer,
      sponsorLogo
    };
  }
});
</script>

<style lang="scss" scoped>
@import '~/style/variables';
@import 'bootstrap/scss/functions';
@import 'bootstrap/scss/variables';
@import 'bootstrap/scss/mixins';

$github: #24292f;
$patreon: #ff424d;
$paypal: #003087;

.sponsor-page {
  --gold: #c9971c;
  --silver: #8a97a8;
  --bronze: #b8733a;
  --backers: #d6336c;

  h1,
  h2,
  h3 {
    color: var(--ms-ink);
    font-weight: 700;
    letter-spacing: -0.02em;
  }
}

.sp-eyebrow {
  display: inline-block;
  margin-bottom: 0.75rem;
  color: var(--ms-primary);
  font-size: 0.8rem;
  font-weight: 650;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.sp-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.sp-btn {
  display: inline-flex;
  gap: 0.5rem;
  align-items: center;
  justify-content: center;
  height: 44px;
  padding: 0 1.1rem;
  border-radius: 10px;
  font-size: 0.95rem;
  font-weight: 600;

  @include media-breakpoint-down(sm) {
    flex: 1 1 100%;
  }
}

.sp-btn-github {
  @include button-variant($github, $github);
}

.sp-btn-patreon {
  @include button-variant($patreon, $patreon, $white);
}

.sp-btn-paypal {
  @include button-variant($paypal, $paypal);
}

/* Hero ---------------------------------------------------------------------- */
.sp-hero {
  position: relative;
  overflow: hidden;
  border-bottom: 1px solid var(--ms-border);
  background:
    radial-gradient(1000px 420px at 85% -10%, rgba(#d6336c, 0.1), transparent 60%),
    radial-gradient(700px 360px at -10% 110%, rgba($primary, 0.08), transparent 60%),
    linear-gradient(180deg, #fdf8fa, #fff);

  &::before {
    content: '';
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 1px 1px, rgba(15, 27, 45, 0.08) 1px, transparent 0) 0 0 / 22px 22px;
    mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.7), transparent 85%);
    pointer-events: none;
  }

  &-inner {
    position: relative;
    display: grid;
    gap: 2rem;
    align-items: center;
    max-width: 1200px;
    margin: 0 auto;
    padding: 3rem 1.25rem 3.5rem;

    @include media-breakpoint-up(lg) {
      grid-template-columns: 1.4fr 1fr;
      gap: 3rem;
      padding: 4.5rem 2rem 5rem;
    }
  }

  h1 {
    margin-bottom: 1rem;
    font-size: clamp(2rem, 5vw, 3.1rem);
    line-height: 1.1;
  }

  &-art {
    justify-self: center;
    width: 100%;
    max-width: 440px;
    height: auto;

    @include media-breakpoint-down(lg) {
      display: none;
    }
  }
}

.sp-lead {
  max-width: 34rem;
  margin-bottom: 1.75rem;
  color: var(--ms-text);
  font-size: 1.1rem;
  line-height: 1.65;
}

/* Sections ------------------------------------------------------------------ */
.sp-section {
  scroll-margin-top: 88px;
  max-width: 1200px;
  margin: 0 auto;
  padding: 3rem 1.25rem 0;

  @include media-breakpoint-up(lg) {
    padding: 4rem 2rem 0;
  }

  &:last-child {
    padding-bottom: 4rem;
  }
}

.sp-heading {
  max-width: 44rem;
  margin-bottom: 1.75rem;

  h2 {
    margin-bottom: 0.5rem;
    font-size: 1.75rem;
  }

  p {
    margin: 0;
    color: var(--ms-muted);
    font-size: 1.05rem;
    line-height: 1.6;
  }

  &--center {
    margin-right: auto;
    margin-left: auto;
    text-align: center;
  }
}

.sp-note {
  margin: 0.6rem 0 0;
  color: var(--ms-subtle);
  font-size: 0.85rem;
}

/* Reach --------------------------------------------------------------------- */
.sp-stats {
  display: grid;
  grid-template-columns: 1fr;
  overflow: hidden;
  border: 1px solid var(--ms-border);
  border-radius: 16px;
  background: var(--ms-border);
  gap: 1px;

  @include media-breakpoint-up(md) {
    grid-template-columns: repeat(5, 1fr);
  }
}

.sp-stat {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 1.25rem 1.4rem;
  background: #fff;

  // Phones: one row per number, value beside its label
  @include media-breakpoint-down(md) {
    flex-direction: row;
    gap: 1rem;
    align-items: baseline;
    padding: 0.85rem 1.25rem;
  }

  &-value {
    color: var(--ms-ink);
    font-size: 1.75rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.1;

    @include media-breakpoint-down(md) {
      flex: none;
      min-width: 5.5rem;
      font-size: 1.35rem;
    }
  }

  &-label {
    color: var(--ms-muted);
    font-size: 0.85rem;
  }
}

.sp-research {
  margin-top: 1.25rem;
}

/* Tiers --------------------------------------------------------------------- */
.sp-tier--gold {
  --tier: var(--gold);
}

.sp-tier--silver {
  --tier: var(--silver);
}

.sp-tier--bronze {
  --tier: var(--bronze);
}

.sp-tier--backers {
  --tier: var(--backers);
}

.sp-dot {
  display: inline-block;
  width: 0.6rem;
  height: 0.6rem;
  border-radius: 50%;
  background: var(--tier);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--tier) 22%, transparent);
}

.sp-tiers {
  display: grid;
  gap: 1rem;

  @include media-breakpoint-up(md) {
    grid-template-columns: repeat(3, 1fr);
  }
}

.sp-tier {
  display: flex;
  flex-direction: column;
  padding: 1.75rem;
  border: 1px solid var(--ms-border);
  border-radius: 16px;
  background: #fff;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;

  &:hover {
    border-color: var(--ms-border-strong);
    box-shadow: var(--ms-shadow);
  }

  &--gold {
    border-color: color-mix(in srgb, var(--gold) 45%, var(--ms-border));
    background: linear-gradient(180deg, color-mix(in srgb, var(--gold) 7%, #fff), #fff 55%);
  }

  &-name {
    display: inline-flex;
    gap: 0.6rem;
    align-items: center;
    color: var(--ms-ink);
    font-size: 0.8rem;
    font-weight: 650;
    letter-spacing: 0.06em;
    text-transform: uppercase;
  }

  &-price {
    margin: 1rem 0 1.25rem;
    padding-bottom: 1.25rem;
    border-bottom: 1px solid var(--ms-border);
    color: var(--ms-ink);
    font-size: 2.4rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1;

    small {
      margin-left: 0.25rem;
      color: var(--ms-muted);
      font-size: 0.9rem;
      font-weight: 500;
      letter-spacing: 0;
    }
  }
}

.sp-perks {
  display: grid;
  gap: 0.6rem;
  margin: 0;
  padding: 0;
  list-style: none;
  color: var(--ms-text);
  font-size: 0.95rem;

  li {
    display: flex;
    gap: 0.6rem;
    align-items: baseline;
  }
}

.sp-tier-actions {
  display: flex;
  gap: 0.5rem;
  margin-top: auto;
  padding-top: 1.5rem;

  .sp-btn {
    flex: 1 1 0;
  }
}

.sp-btn-sm {
  height: 38px;
  padding: 0 0.75rem;
  border-radius: 8px;
  font-size: 0.875rem;
}

.sp-perk-icon {
  flex: none;
  color: var(--tier);
}

.sp-cta {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem 1.5rem;
  align-items: center;
  justify-content: space-between;
  margin-top: 1rem;
  padding: 1.25rem 1.5rem;
  border: 1px solid var(--ms-border);
  border-radius: 16px;
  background: var(--ms-surface);

  p {
    margin: 0;
    color: var(--ms-text);
  }

  svg {
    color: var(--ms-primary);
  }
}

/* Sponsor wall -------------------------------------------------------------- */
.sp-wall {
  padding: 2rem 1.25rem;
  border: 1px solid var(--ms-border);
  border-radius: 16px;
  background: radial-gradient(600px 200px at 50% 0%, rgba(#d6336c, 0.06), transparent 70%), var(--ms-surface);

  @include media-breakpoint-up(md) {
    padding: 3rem 2.5rem;
  }
}

.sp-group {
  display: flex;
  flex-direction: column;
  align-items: center;

  & + & {
    margin-top: 2.25rem;
  }

  &-title {
    display: inline-flex;
    gap: 0.6rem;
    align-items: center;
    margin-bottom: 1rem;
    color: var(--ms-muted);
    font-size: 0.75rem;
    font-weight: 650;
    letter-spacing: 0.08em;
    text-transform: uppercase;
  }
}

.sp-logos {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  justify-content: center;
}

.sp-logo {
  display: inline-flex;
  gap: 0.5rem;
  align-items: center;
  justify-content: center;
  min-width: 140px;
  height: 72px;
  padding: 0.75rem 1.25rem;
  border: 1px solid var(--ms-border);
  border-radius: 12px;
  background: #fff;
  color: var(--ms-ink);
  font-weight: 600;
  text-decoration: none;
  transition:
    border-color 0.15s,
    box-shadow 0.15s;

  img {
    max-width: 160px;
    height: 100%;
    object-fit: contain;
  }

  &-name {
    font-size: 1.1rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    line-height: 1.15;
  }

  &--gold {
    min-width: 200px;
    height: 104px;

    .sp-logo-name {
      font-size: 1.4rem;
    }
  }

  // Phones: two tiles per row
  @include media-breakpoint-down(sm) {
    flex: 1 1 calc(50% - 0.75rem);
    min-width: 0;
    height: 64px;
    padding: 0.5rem 0.75rem;
    font-size: 0.85rem;
    line-height: 1.25;
    text-align: center;

    &--gold {
      height: 88px;
    }
  }

  &--empty {
    border-style: dashed;
    border-color: var(--ms-border-strong);
    background: transparent;
    color: var(--ms-muted);
    font-size: 0.9rem;
    font-weight: 500;
  }
}

a.sp-logo:hover {
  border-color: var(--ms-border-strong);
  box-shadow: var(--ms-shadow);
  color: var(--ms-ink);
}

.sp-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  justify-content: center;
}

.sp-chip {
  display: inline-flex;
  gap: 0.5rem;
  align-items: center;
  height: 36px;
  padding: 0 0.9rem 0 0.4rem;
  border: 1px solid var(--ms-border);
  border-radius: 50rem;
  background: #fff;
  color: var(--ms-ink);
  font-size: 0.9rem;
  font-weight: 500;
  text-decoration: none;
  transition: border-color 0.15s;

  img {
    width: 26px;
    height: 26px;
    border-radius: 50%;
  }

  .sp-chip-heart {
    margin-left: 0.4rem;
  }
}

a.sp-chip:hover {
  border-color: var(--ms-border-strong);
  color: var(--ms-ink);
}

.sp-chip-heart {
  color: var(--backers);
}

/* PayPal and bank transfer -------------------------------------------------- */
.sp-other {
  display: grid;
  gap: 1rem;

  @include media-breakpoint-up(lg) {
    grid-template-columns: 1fr 1.5fr;
  }
}

.sp-card {
  display: flex;
  flex-direction: column;
  padding: 1.75rem;
  border: 1px solid var(--ms-border);
  border-radius: 16px;
  background: #fff;

  h3 {
    margin: 1rem 0 0.4rem;
    font-size: 1.2rem;
  }

  p {
    margin-bottom: 1.25rem;
    color: var(--ms-muted);
    line-height: 1.6;
  }

  &-icon {
    display: grid;
    place-items: center;
    flex: none;
    align-self: flex-start;
    width: 2.6rem;
    height: 2.6rem;
    border-radius: 10px;
    background: rgba(var(--ms-primary-rgb), 0.1);
    color: var(--ms-primary);
    font-size: 1.1rem;

    &--paypal {
      background: rgba($paypal, 0.1);
      color: $paypal;
    }
  }
}

.sp-bank {
  display: grid;
  gap: 0.6rem;
}
</style>

<i18n>
{
  "en": {
    "$meta": {
      "title": "Sponsor",
      "description": "Sponsor Meteostat and help keep weather and climate data open and free for everyone."
    },
    "eyebrow": "Open weather and climate data",
    "$title": "Sponsor Open Weather Data",
    "$description": "Meteostat is free and open for everyone. Sponsors keep it running and help the educational and research projects that use Meteostat data reach their goals.",
    "whyTitle": "Why Sponsor Meteostat?",
    "$whyText": "Your sponsorship pays for servers, data processing and development, so Meteostat stays free for everyone. In return, your name or logo reaches a large community of developers, researchers and weather enthusiasts.",
    "$reach": {
      "downloads": "Python downloads per month",
      "visitors": "website visitors per month",
      "stars": "stars on GitHub",
      "apiUsers": "API users",
      "requests": "API and data requests per month"
    },
    "$asOf": "As of {date}",
    "tiersTitle": "Sponsorship Tiers",
    "$tiersText": "Pick a tier on GitHub Sponsors or Patreon. Your sponsorship shows up on this page automatically.",
    "perMonth": "per month",
    "gold": "Gold",
    "silver": "Silver",
    "bronze": "Bronze",
    "backers": "Backers",
    "perkName": "Your name on this page",
    "perkLogo": "Your logo and link on this page",
    "perkReadme": "Your logo and link in our GitHub README",
    "perkHome": "Your logo and link on the home page",
    "perkFooter": "Your logo and link in the website footer",
    "everythingIn": "Everything in {tier}",
    "$oneTime": "Prefer a one-time contribution? One-time sponsors are listed as backers for 12 months.",
    "sponsorsTitle": "Our Sponsors",
    "$sponsorsText": "Thank you for keeping Meteostat open and free!",
    "$noSponsors": "No sponsors yet. Yours could be the first name here!",
    "otherTitle": "Other Ways to Give",
    "$otherText": "Prefer PayPal or a bank transfer? Both work for recurring and one-time contributions.",
    "bank": "Bank Transfer",
    "$bankText": "Set up a recurring payment or make a one-time contribution via bank transfer.",
    "recipient": "Recipient",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "Paid via PayPal or bank transfer and want to be listed? {contact}.",
    "contactUs": "Let us know",
    "$paypalText": "Give once or every month, by card or with your PayPal balance.",
    "yourLogo": "Your logo here"
  },
  "de": {
    "$meta": {
      "title": "Sponsoring",
      "description": "Unterstützen Sie Meteostat und helfen Sie, Wetter- und Klimadaten für alle frei zugänglich zu halten."
    },
    "eyebrow": "Offene Wetter- und Klimadaten",
    "$title": "Das Wetter ist ein Gemeingut",
    "$description": "Meteostat ist offen und kostenlos für alle. Sponsoren halten das Projekt am Laufen und helfen Bildungs- und Forschungsprojekten, die Meteostat-Daten nutzen, ihre Ziele zu erreichen.",
    "whyTitle": "Warum Meteostat unterstützen?",
    "$whyText": "Ihr Sponsoring finanziert Server, Datenverarbeitung und Entwicklung, damit Meteostat für alle kostenlos bleibt. Im Gegenzug erreicht Ihr Name oder Logo eine große Gemeinschaft aus Entwicklern, Forschenden und Wetterbegeisterten.",
    "$reach": {
      "downloads": "Python-Downloads pro Monat",
      "visitors": "Website-Besucher pro Monat",
      "stars": "Sterne auf GitHub",
      "apiUsers": "API-Nutzer",
      "requests": "API- und Daten-Anfragen pro Monat"
    },
    "$asOf": "Stand: {date}",
    "tiersTitle": "Sponsoring-Stufen",
    "$tiersText": "Wählen Sie eine Stufe auf GitHub Sponsors oder Patreon. Ihr Sponsoring erscheint automatisch auf dieser Seite.",
    "perMonth": "pro Monat",
    "gold": "Gold",
    "silver": "Silber",
    "bronze": "Bronze",
    "backers": "Unterstützer",
    "perkName": "Ihr Name auf dieser Seite",
    "perkLogo": "Ihr Logo mit Link auf dieser Seite",
    "perkReadme": "Ihr Logo mit Link in unserem GitHub-README",
    "perkHome": "Ihr Logo mit Link auf der Startseite",
    "perkFooter": "Ihr Logo mit Link in der Fußzeile der Website",
    "everythingIn": "Alles aus {tier}",
    "$oneTime": "Lieber einmalig unterstützen? Einmalige Sponsoren werden 12 Monate lang als Unterstützer aufgeführt.",
    "sponsorsTitle": "Unsere Sponsoren",
    "$sponsorsText": "Danke, dass Sie Meteostat offen und kostenlos halten!",
    "$noSponsors": "Noch keine Sponsoren. Ihr Name könnte der erste sein!",
    "otherTitle": "Weitere Möglichkeiten",
    "$otherText": "Lieber per PayPal oder Überweisung? Beides funktioniert für regelmäßige und einmalige Beiträge.",
    "bank": "Überweisung",
    "$bankText": "Richten Sie einen Dauerauftrag ein oder unterstützen Sie Meteostat einmalig per Überweisung.",
    "recipient": "Empfänger",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "Per PayPal oder Überweisung bezahlt und Sie möchten aufgeführt werden? {contact}.",
    "contactUs": "Schreiben Sie uns",
    "$paypalText": "Einmalig oder monatlich, per Karte oder mit Ihrem PayPal-Guthaben.",
    "yourLogo": "Ihr Logo hier"
  },
  "it": {
    "$meta": {
      "title": "Sponsorizza",
      "description": "Sponsorizza Meteostat e aiuta a mantenere i dati meteo e climatici aperti e gratuiti per tutti."
    },
    "eyebrow": "Dati meteo e climatici aperti",
    "$title": "Democratizziamo i dati meteo",
    "$description": "Meteostat è aperto e gratuito per tutti. Gli sponsor lo mantengono attivo e aiutano i progetti didattici e di ricerca che usano i dati di Meteostat a raggiungere i propri obiettivi.",
    "whyTitle": "Perché sponsorizzare Meteostat?",
    "$whyText": "La tua sponsorizzazione copre server, elaborazione dei dati e sviluppo, così Meteostat resta gratuito per tutti. In cambio, il tuo nome o logo raggiunge una vasta comunità di sviluppatori, ricercatori e appassionati di meteo.",
    "$reach": {
      "downloads": "download Python al mese",
      "visitors": "visitatori del sito al mese",
      "stars": "stelle su GitHub",
      "apiUsers": "utenti dell'API",
      "requests": "richieste API e di dati al mese"
    },
    "$asOf": "Aggiornato a {date}",
    "tiersTitle": "Livelli di sponsorizzazione",
    "$tiersText": "Scegli un livello su GitHub Sponsors o Patreon. La tua sponsorizzazione appare automaticamente su questa pagina.",
    "perMonth": "al mese",
    "gold": "Oro",
    "silver": "Argento",
    "bronze": "Bronzo",
    "backers": "Sostenitori",
    "perkName": "Il tuo nome su questa pagina",
    "perkLogo": "Il tuo logo con link su questa pagina",
    "perkReadme": "Il tuo logo con link nel nostro README su GitHub",
    "perkHome": "Il tuo logo con link nella home page",
    "perkFooter": "Il tuo logo con link nel piè di pagina del sito",
    "everythingIn": "Tutto ciò che include {tier}",
    "$oneTime": "Preferisci un contributo una tantum? Gli sponsor una tantum sono elencati come sostenitori per 12 mesi.",
    "sponsorsTitle": "I nostri sponsor",
    "$sponsorsText": "Grazie per mantenere Meteostat aperto e gratuito!",
    "$noSponsors": "Ancora nessuno sponsor. Il tuo potrebbe essere il primo nome qui!",
    "otherTitle": "Altri modi per contribuire",
    "$otherText": "Preferisci PayPal o un bonifico bancario? Entrambi vanno bene per contributi periodici o una tantum.",
    "bank": "Bonifico bancario",
    "$bankText": "Imposta un bonifico periodico o fai un contributo una tantum tramite bonifico bancario.",
    "recipient": "Beneficiario",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "Hai pagato con PayPal o bonifico e vuoi essere elencato? {contact}.",
    "contactUs": "Faccelo sapere",
    "$paypalText": "Contribuisci una volta o ogni mese, con carta o con il saldo PayPal.",
    "yourLogo": "Il tuo logo qui"
  },
  "es": {
    "$meta": {
      "title": "Patrocinar",
      "description": "Patrocina Meteostat y ayuda a mantener los datos meteorológicos y climáticos abiertos y gratuitos para todos."
    },
    "eyebrow": "Datos meteorológicos y climáticos abiertos",
    "$title": "Democraticemos los datos meteorológicos",
    "$description": "Meteostat es abierto y gratuito para todos. Los patrocinadores lo mantienen en marcha y ayudan a los proyectos educativos y de investigación que utilizan los datos de Meteostat a alcanzar sus objetivos.",
    "whyTitle": "¿Por qué patrocinar Meteostat?",
    "$whyText": "Tu patrocinio paga servidores, procesamiento de datos y desarrollo, para que Meteostat siga siendo gratuito para todos. A cambio, tu nombre o logotipo llega a una gran comunidad de desarrolladores, investigadores y aficionados a la meteorología.",
    "$reach": {
      "downloads": "descargas de Python al mes",
      "visitors": "visitantes del sitio web al mes",
      "stars": "estrellas en GitHub",
      "apiUsers": "usuarios de la API",
      "requests": "solicitudes a la API y de datos al mes"
    },
    "$asOf": "Datos de {date}",
    "tiersTitle": "Niveles de patrocinio",
    "$tiersText": "Elige un nivel en GitHub Sponsors o Patreon. Tu patrocinio aparecerá automáticamente en esta página.",
    "perMonth": "al mes",
    "gold": "Oro",
    "silver": "Plata",
    "bronze": "Bronce",
    "backers": "Mecenas",
    "perkName": "Tu nombre en esta página",
    "perkLogo": "Tu logotipo con enlace en esta página",
    "perkReadme": "Tu logotipo con enlace en nuestro README de GitHub",
    "perkHome": "Tu logotipo con enlace en la página de inicio",
    "perkFooter": "Tu logotipo con enlace en el pie de página del sitio",
    "everythingIn": "Todo lo de {tier}",
    "$oneTime": "¿Prefieres una aportación única? Los patrocinadores puntuales aparecen como mecenas durante 12 meses.",
    "sponsorsTitle": "Nuestros patrocinadores",
    "$sponsorsText": "¡Gracias por mantener Meteostat abierto y gratuito!",
    "$noSponsors": "Aún no hay patrocinadores. ¡El tuyo podría ser el primer nombre aquí!",
    "otherTitle": "Otras formas de contribuir",
    "$otherText": "¿Prefieres PayPal o una transferencia bancaria? Ambas opciones sirven para aportaciones periódicas o únicas.",
    "bank": "Transferencia bancaria",
    "$bankText": "Configura una transferencia periódica o haz una aportación única por transferencia bancaria.",
    "recipient": "Beneficiario",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "¿Has pagado por PayPal o transferencia y quieres aparecer en la lista? {contact}.",
    "contactUs": "Avísanos",
    "$paypalText": "Aporta una vez o cada mes, con tarjeta o con tu saldo de PayPal.",
    "yourLogo": "Tu logotipo aquí"
  },
  "nl": {
    "$meta": {
      "title": "Sponsor",
      "description": "Sponsor Meteostat en help weer- en klimaatgegevens open en gratis te houden voor iedereen."
    },
    "eyebrow": "Open weer- en klimaatgegevens",
    "$title": "Weerdata voor iedereen",
    "$description": "Meteostat is open en gratis voor iedereen. Sponsors houden het draaiende en helpen onderwijs- en onderzoeksprojecten die Meteostat-gegevens gebruiken hun doelen te bereiken.",
    "whyTitle": "Waarom Meteostat sponsoren?",
    "$whyText": "Jouw sponsoring betaalt servers, gegevensverwerking en ontwikkeling, zodat Meteostat gratis blijft voor iedereen. In ruil daarvoor bereikt jouw naam of logo een grote gemeenschap van ontwikkelaars, onderzoekers en weerliefhebbers.",
    "$reach": {
      "downloads": "Python-downloads per maand",
      "visitors": "websitebezoekers per maand",
      "stars": "sterren op GitHub",
      "apiUsers": "API-gebruikers",
      "requests": "API- en dataverzoeken per maand"
    },
    "$asOf": "Stand van {date}",
    "tiersTitle": "Sponsorniveaus",
    "$tiersText": "Kies een niveau op GitHub Sponsors of Patreon. Jouw sponsoring verschijnt automatisch op deze pagina.",
    "perMonth": "per maand",
    "gold": "Goud",
    "silver": "Zilver",
    "bronze": "Brons",
    "backers": "Supporters",
    "perkName": "Jouw naam op deze pagina",
    "perkLogo": "Jouw logo met link op deze pagina",
    "perkReadme": "Jouw logo met link in onze GitHub-README",
    "perkHome": "Jouw logo met link op de startpagina",
    "perkFooter": "Jouw logo met link in de footer van de website",
    "everythingIn": "Alles van {tier}",
    "$oneTime": "Liever een eenmalige bijdrage? Eenmalige sponsors worden 12 maanden als supporter vermeld.",
    "sponsorsTitle": "Onze sponsors",
    "$sponsorsText": "Bedankt dat je Meteostat open en gratis houdt!",
    "$noSponsors": "Nog geen sponsors. Jouw naam kan de eerste zijn!",
    "otherTitle": "Andere manieren om te geven",
    "$otherText": "Liever PayPal of een bankoverschrijving? Beide werken voor periodieke en eenmalige bijdragen.",
    "bank": "Bankoverschrijving",
    "$bankText": "Stel een periodieke overboeking in of doe een eenmalige bijdrage via een bankoverschrijving.",
    "recipient": "Ontvanger",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "Betaald via PayPal of bankoverschrijving en wil je vermeld worden? {contact}.",
    "contactUs": "Laat het ons weten",
    "$paypalText": "Geef eenmalig of elke maand, met je kaart of je PayPal-saldo.",
    "yourLogo": "Jouw logo hier"
  },
  "fr": {
    "$meta": {
      "title": "Sponsoriser",
      "description": "Sponsorisez Meteostat et aidez à garder les données météorologiques et climatiques ouvertes et gratuites pour tous."
    },
    "eyebrow": "Données météo et climatiques ouvertes",
    "$title": "Démocratisons les données météo",
    "$description": "Meteostat est ouvert et gratuit pour tous. Les sponsors le font vivre et aident les projets éducatifs et de recherche qui utilisent les données de Meteostat à atteindre leurs objectifs.",
    "whyTitle": "Pourquoi sponsoriser Meteostat ?",
    "$whyText": "Votre sponsoring finance les serveurs, le traitement des données et le développement, pour que Meteostat reste gratuit pour tous. En retour, votre nom ou votre logo touche une large communauté de développeurs, de chercheurs et de passionnés de météo.",
    "$reach": {
      "downloads": "téléchargements Python par mois",
      "visitors": "visiteurs du site par mois",
      "stars": "étoiles sur GitHub",
      "apiUsers": "utilisateurs de l'API",
      "requests": "requêtes API et de données par mois"
    },
    "$asOf": "Chiffres de {date}",
    "tiersTitle": "Niveaux de sponsoring",
    "$tiersText": "Choisissez un niveau sur GitHub Sponsors ou Patreon. Votre sponsoring apparaît automatiquement sur cette page.",
    "perMonth": "par mois",
    "gold": "Or",
    "silver": "Argent",
    "bronze": "Bronze",
    "backers": "Soutiens",
    "perkName": "Votre nom sur cette page",
    "perkLogo": "Votre logo avec lien sur cette page",
    "perkReadme": "Votre logo avec lien dans notre README GitHub",
    "perkHome": "Votre logo avec lien sur la page d'accueil",
    "perkFooter": "Votre logo avec lien dans le pied de page du site",
    "everythingIn": "Tout le niveau {tier}",
    "$oneTime": "Vous préférez une contribution ponctuelle ? Les sponsors ponctuels figurent parmi les soutiens pendant 12 mois.",
    "sponsorsTitle": "Nos sponsors",
    "$sponsorsText": "Merci de garder Meteostat ouvert et gratuit !",
    "$noSponsors": "Pas encore de sponsors. Votre nom pourrait être le premier !",
    "otherTitle": "Autres façons de contribuer",
    "$otherText": "Vous préférez PayPal ou un virement bancaire ? Les deux conviennent aux contributions régulières et ponctuelles.",
    "bank": "Virement bancaire",
    "$bankText": "Mettez en place un virement permanent ou faites une contribution ponctuelle par virement bancaire.",
    "recipient": "Bénéficiaire",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "Vous avez payé par PayPal ou virement et souhaitez figurer dans la liste ? {contact}.",
    "contactUs": "Écrivez-nous",
    "$paypalText": "Donnez une fois ou chaque mois, par carte ou avec votre solde PayPal.",
    "yourLogo": "Votre logo ici"
  },
  "pt": {
    "$meta": {
      "title": "Patrocinar",
      "description": "Patrocine o Meteostat e ajude a manter os dados meteorológicos e climáticos abertos e gratuitos para todos."
    },
    "eyebrow": "Dados meteorológicos e climáticos abertos",
    "$title": "Vamos democratizar os dados meteorológicos",
    "$description": "O Meteostat é aberto e gratuito para todos. Os patrocinadores mantêm-no a funcionar e ajudam os projetos educativos e de investigação que utilizam os dados do Meteostat a alcançar os seus objetivos.",
    "whyTitle": "Porquê patrocinar o Meteostat?",
    "$whyText": "O seu patrocínio paga servidores, processamento de dados e desenvolvimento, para que o Meteostat continue gratuito para todos. Em troca, o seu nome ou logótipo chega a uma grande comunidade de programadores, investigadores e entusiastas da meteorologia.",
    "$reach": {
      "downloads": "downloads de Python por mês",
      "visitors": "visitantes do site por mês",
      "stars": "estrelas no GitHub",
      "apiUsers": "utilizadores da API",
      "requests": "pedidos à API e de dados por mês"
    },
    "$asOf": "Dados de {date}",
    "tiersTitle": "Níveis de patrocínio",
    "$tiersText": "Escolha um nível no GitHub Sponsors ou no Patreon. O seu patrocínio aparece automaticamente nesta página.",
    "perMonth": "por mês",
    "gold": "Ouro",
    "silver": "Prata",
    "bronze": "Bronze",
    "backers": "Apoiantes",
    "perkName": "O seu nome nesta página",
    "perkLogo": "O seu logótipo com link nesta página",
    "perkReadme": "O seu logótipo com link no nosso README do GitHub",
    "perkHome": "O seu logótipo com link na página inicial",
    "perkFooter": "O seu logótipo com link no rodapé do site",
    "everythingIn": "Tudo do nível {tier}",
    "$oneTime": "Prefere uma contribuição única? Os patrocinadores pontuais aparecem como apoiantes durante 12 meses.",
    "sponsorsTitle": "Os nossos patrocinadores",
    "$sponsorsText": "Obrigado por manterem o Meteostat aberto e gratuito!",
    "$noSponsors": "Ainda não há patrocinadores. O seu nome pode ser o primeiro!",
    "otherTitle": "Outras formas de contribuir",
    "$otherText": "Prefere PayPal ou transferência bancária? Ambos servem para contribuições periódicas ou únicas.",
    "bank": "Transferência bancária",
    "$bankText": "Configure uma transferência periódica ou faça uma contribuição única por transferência bancária.",
    "recipient": "Beneficiário",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "Pagou por PayPal ou transferência e quer aparecer na lista? {contact}.",
    "contactUs": "Avise-nos",
    "$paypalText": "Contribua uma vez ou todos os meses, com cartão ou saldo PayPal.",
    "yourLogo": "O seu logótipo aqui"
  },
  "ru": {
    "$meta": {
      "title": "Спонсорство",
      "description": "Станьте спонсором Meteostat и помогите сохранить данные о погоде и климате открытыми и бесплатными для всех."
    },
    "eyebrow": "Открытые данные о погоде и климате",
    "$title": "Сделаем данные о погоде доступными для всех",
    "$description": "Meteostat открыт и бесплатен для всех. Спонсоры поддерживают его работу и помогают образовательным и исследовательским проектам, использующим данные Meteostat, достигать своих целей.",
    "whyTitle": "Зачем поддерживать Meteostat?",
    "$whyText": "Ваше спонсорство оплачивает серверы, обработку данных и разработку, чтобы Meteostat оставался бесплатным для всех. Взамен ваше имя или логотип увидит большое сообщество разработчиков, исследователей и любителей погоды.",
    "$reach": {
      "downloads": "загрузок Python в месяц",
      "visitors": "посетителей сайта в месяц",
      "stars": "звёзд на GitHub",
      "apiUsers": "пользователей API",
      "requests": "запросов к API и данным в месяц"
    },
    "$asOf": "Данные на {date}",
    "tiersTitle": "Уровни спонсорства",
    "$tiersText": "Выберите уровень на GitHub Sponsors или Patreon. Ваше спонсорство автоматически появится на этой странице.",
    "perMonth": "в месяц",
    "gold": "Золото",
    "silver": "Серебро",
    "bronze": "Бронза",
    "backers": "Меценаты",
    "perkName": "Ваше имя на этой странице",
    "perkLogo": "Ваш логотип со ссылкой на этой странице",
    "perkReadme": "Ваш логотип со ссылкой в нашем README на GitHub",
    "perkHome": "Ваш логотип со ссылкой на главной странице",
    "perkFooter": "Ваш логотип со ссылкой в подвале сайта",
    "everythingIn": "Всё из уровня «{tier}»",
    "$oneTime": "Предпочитаете разовый взнос? Разовые спонсоры указываются как меценаты в течение 12 месяцев.",
    "sponsorsTitle": "Наши спонсоры",
    "$sponsorsText": "Спасибо, что помогаете Meteostat оставаться открытым и бесплатным!",
    "$noSponsors": "Спонсоров пока нет. Ваше имя может стать первым!",
    "otherTitle": "Другие способы поддержки",
    "$otherText": "Предпочитаете PayPal или банковский перевод? Оба способа подходят для регулярных и разовых взносов.",
    "bank": "Банковский перевод",
    "$bankText": "Настройте регулярный платёж или сделайте разовый взнос банковским переводом.",
    "recipient": "Получатель",
    "iban": "IBAN",
    "bic": "BIC",
    "$listedNote": "Оплатили через PayPal или банковский перевод и хотите попасть в список? {contact}.",
    "contactUs": "Напишите нам",
    "$paypalText": "Разово или ежемесячно, картой или с баланса PayPal.",
    "yourLogo": "Здесь может быть ваш логотип"
  }
}
</i18n>
