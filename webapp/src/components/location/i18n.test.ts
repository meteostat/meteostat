import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { globSync } from 'node:fs';
import { SUPPORTED_LOCALES } from '~/i18n/locales';

const flatten = (value: object, prefix = ''): Record<string, string> =>
  Object.fromEntries(
    Object.entries(value).flatMap(([key, v]) =>
      typeof v === 'string' ? [[prefix + key, v]] : Object.entries(flatten(v, `${prefix}${key}.`))
    )
  );
const placeholders = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map(([, name]) => name).sort();

describe.each(globSync('src/components/**/*.i18n.json'))('%s', (file) => {
  const messages = JSON.parse(readFileSync(file, 'utf8'));
  const english = flatten(messages.en);

  it.each(SUPPORTED_LOCALES)('is complete in %s', (locale) => {
    const translated = flatten(messages[locale]);
    expect(Object.keys(translated).sort()).toEqual(Object.keys(english).sort());
    for (const [key, text] of Object.entries(translated)) {
      expect(text, key).not.toBe('');
      expect(placeholders(text), key).toEqual(placeholders(english[key]));
    }
  });
});
