import { createHmac } from 'node:crypto';
import { describe, expect, it } from 'vitest';
import { hmac, safeEqual, verifyGithub } from './hooks.ts';

const encode = (value: string) => new TextEncoder().encode(value);
const nodeDigest = (algorithm: string) => async (data: Uint8Array) => {
  const { createHash } = await import('node:crypto');
  const buffer = createHash(algorithm).update(data).digest();
  return buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset + buffer.byteLength) as ArrayBuffer;
};

describe('hmac', () => {
  it.each(['md5', 'sha256'])('matches node:crypto for %s, with short and long keys', async (algorithm) => {
    for (const key of ['secret', 'k'.repeat(100)]) {
      const body = '{"data":{"type":"member"}}';
      expect(await hmac(nodeDigest(algorithm), key, encode(body))).toBe(
        createHmac(algorithm, key).update(body).digest('hex')
      );
    }
  });
});

describe('verifyGithub', () => {
  it('accepts the right signature only', async () => {
    const body = '{"action":"created"}';
    const signature = `sha256=${createHmac('sha256', 'secret').update(body).digest('hex')}`;
    expect(await verifyGithub(encode(body), signature, 'secret')).toBe(true);
    expect(await verifyGithub(encode(body), signature, 'other')).toBe(false);
    expect(await verifyGithub(encode(body), null, 'secret')).toBe(false);
  });
});

describe('safeEqual', () => {
  it('compares strings', () => {
    expect(safeEqual('abc', 'abc')).toBe(true);
    expect(safeEqual('abc', 'abd')).toBe(false);
    expect(safeEqual('abc', 'ab')).toBe(false);
  });
});
