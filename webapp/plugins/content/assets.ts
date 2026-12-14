/**
 * Content assets (images next to Markdown files).
 *
 * Every asset gets a content-hashed URL under /assets/content/ that is known while
 * rendering, so the same URL ends up in the SPA chunks and in the worker pre-render.
 * Dev: served by a middleware. Build: emitted with a fixed file name.
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { imageSize } from 'image-size';
/** A registered asset: hashed URL plus intrinsic size (images) */
export interface Image {
  src: string;
  width?: number;
  height?: number;
}

export const ASSET_PREFIX = '/assets/content/';

export class AssetRegistry {
  /** url → absolute file path */
  readonly files = new Map<string, string>();
  private byPath = new Map<string, Image>();

  register(absPath: string): Image {
    const cached = this.byPath.get(absPath);
    if (cached) return cached;
    if (!fs.existsSync(absPath)) throw new Error(`Missing asset ${absPath}`);

    const buffer = fs.readFileSync(absPath);
    const hash = crypto.createHash('sha256').update(buffer).digest('hex').slice(0, 8);
    const ext = path.extname(absPath).toLowerCase();
    const base = path
      .basename(absPath, path.extname(absPath))
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '')
      .slice(0, 48);
    const url = `${ASSET_PREFIX}${base}-${hash}${ext}`;

    let size: { width?: number; height?: number } = {};
    try {
      size = imageSize(buffer);
    } catch {
      // Not an image or unknown format: dimensions stay unknown
    }
    const image: Image = { src: url, width: size.width, height: size.height };
    this.files.set(url, absPath);
    this.byPath.set(absPath, image);
    return image;
  }
}
