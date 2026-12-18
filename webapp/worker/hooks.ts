/**
 * Sponsor webhooks: POST /hooks/sponsors/github and /hooks/sponsors/patreon.
 *
 * Checks the signature, then starts the Webapp Sync Sponsors workflow (repository_dispatch),
 * which regenerates src/data/sponsors.json and deploys. Worker secrets (wrangler secret put):
 *
 *  - SPONSORS_GITHUB_WEBHOOK_SECRET   secret of the GitHub Sponsors webhook ("sponsorship" events)
 *  - SPONSORS_PATREON_WEBHOOK_SECRET  secret of the Patreon webhook (members:pledge:* events)
 *  - SPONSORS_DISPATCH_TOKEN          GitHub token allowed to create repository_dispatch events on meteostat/meteostat
 *
 * Without the secrets of a platform, its endpoint answers 404.
 */

export interface HookEnv {
  SPONSORS_GITHUB_WEBHOOK_SECRET?: string;
  SPONSORS_PATREON_WEBHOOK_SECRET?: string;
  SPONSORS_DISPATCH_TOKEN?: string;
}

export const HOOKS_PATH = /^\/hooks\/sponsors\/(github|patreon)$/;
const DISPATCH_URL = 'https://api.github.com/repos/meteostat/meteostat/dispatches';

type Digest = (data: Uint8Array) => Promise<ArrayBuffer>;

const encoder = new TextEncoder();
const hex = (buffer: ArrayBuffer) => [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, '0')).join('');

/** HMAC (RFC 2104) over any digest with a 64-byte block. WebCrypto has no HMAC-MD5, which Patreon uses */
export async function hmac(digest: Digest, key: string, message: Uint8Array): Promise<string> {
  let keyBytes: Uint8Array = encoder.encode(key);
  if (keyBytes.length > 64) keyBytes = new Uint8Array(await digest(keyBytes));
  const pad = (value: number) => {
    const block = new Uint8Array(64).fill(value);
    keyBytes.forEach((b, i) => (block[i] ^= b));
    return block;
  };
  const concat = (a: Uint8Array, b: Uint8Array) => {
    const out = new Uint8Array(a.length + b.length);
    out.set(a);
    out.set(b, a.length);
    return out;
  };
  const inner = new Uint8Array(await digest(concat(pad(0x36), message)));
  return hex(await digest(concat(pad(0x5c), inner)));
}

/** Constant-time comparison of two hex strings */
export function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

const sha256: Digest = (data) => crypto.subtle.digest('SHA-256', data);
// MD5 is a non-standard digest that Cloudflare Workers support
const md5: Digest = (data) => crypto.subtle.digest('MD5', data);

/** X-Hub-Signature-256: sha256=<hex> */
export async function verifyGithub(body: Uint8Array, header: string | null, secret: string): Promise<boolean> {
  if (!header?.startsWith('sha256=')) return false;
  return safeEqual(header.slice(7).toLowerCase(), await hmac(sha256, secret, body));
}

/** X-Patreon-Signature: <hex of HMAC-MD5> */
export async function verifyPatreon(body: Uint8Array, header: string | null, secret: string): Promise<boolean> {
  if (!header) return false;
  return safeEqual(header.toLowerCase(), await hmac(md5, secret, body));
}

export async function handleSponsorHook(request: Request, env: HookEnv, platform: string): Promise<Response> {
  const secret = platform === 'github' ? env.SPONSORS_GITHUB_WEBHOOK_SECRET : env.SPONSORS_PATREON_WEBHOOK_SECRET;
  if (!secret || !env.SPONSORS_DISPATCH_TOKEN) return new Response('Not found', { status: 404 });
  if (request.method !== 'POST') return new Response('Method not allowed', { status: 405, headers: { allow: 'POST' } });

  const body = new Uint8Array(await request.arrayBuffer());
  const valid =
    platform === 'github'
      ? await verifyGithub(body, request.headers.get('x-hub-signature-256'), secret)
      : await verifyPatreon(body, request.headers.get('x-patreon-signature'), secret);
  if (!valid) return new Response('Invalid signature', { status: 401 });

  // GitHub sends a ping when the webhook is created
  if (platform === 'github' && request.headers.get('x-github-event') !== 'sponsorship') {
    return new Response(null, { status: 204 });
  }

  const dispatch = await fetch(DISPATCH_URL, {
    method: 'POST',
    headers: {
      accept: 'application/vnd.github+json',
      authorization: `Bearer ${env.SPONSORS_DISPATCH_TOKEN}`,
      'content-type': 'application/json',
      'user-agent': 'meteostat-webapp',
      'x-github-api-version': '2022-11-28'
    },
    body: JSON.stringify({ event_type: 'sponsors', client_payload: { platform } })
  });
  if (!dispatch.ok) {
    console.error(`repository_dispatch failed: ${dispatch.status} ${await dispatch.text()}`);
    return new Response('Dispatch failed', { status: 502 });
  }
  return new Response(null, { status: 202 });
}
