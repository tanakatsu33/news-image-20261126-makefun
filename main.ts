// make.fun entry for news-image-20261126 (Node 22, standard library only).
// The front page is drawn ahead of time by draw.py into entry.png beside this file;
// running this program copies those exact bytes to /output/entry.png.
//
// Local check (MAKEFUN_OUTPUT_DIR stands in for /output):
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync } from 'node:fs';
import { join } from 'node:path';

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
copyFileSync(new URL('./entry.png', import.meta.url), join(outDir, 'entry.png'));
