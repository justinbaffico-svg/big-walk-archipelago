#!/usr/bin/env node
// Read-only Git export, with measurement hooks only, inside this repository's ignored cache.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dest = path.join(root, '.cache/graphics-baseline');
const sha = execFileSync('git', ['rev-parse', 'main'], {cwd: root, encoding: 'utf8'}).trim();
fs.mkdirSync(dest, {recursive: true});
const archive = execFileSync('git', ['archive', 'main'], {cwd: root, maxBuffer: 256 * 1024 * 1024});
execFileSync('tar', ['-x', '-C', dest], {input: archive});
if (!fs.existsSync(path.join(dest, 'node_modules'))) fs.symlinkSync(path.join(root, 'node_modules'), path.join(dest, 'node_modules'));
for (const file of ['packages/client/src/core/GraphicsProbe.ts', 'packages/client/graphics-benchmark-game.html', 'packages/client/src/dev/graphicsBenchmarkGame.ts']) {
  fs.mkdirSync(path.dirname(path.join(dest, file)), {recursive: true});
  fs.copyFileSync(path.join(root, file), path.join(dest, file));
}
const loopPath = path.join(dest, 'packages/client/src/core/GameLoop.tsx');
let loop = fs.readFileSync(loopPath, 'utf8');
if (!loop.includes('__graphicsProbe')) {
  if (!loop.includes('  useFrame((_, rawDt) => {') || !loop.includes('  const frames = useRef(0);')) throw new Error('GameLoop shape changed; adapt the probe hook before measuring');
  loop = loop.replace("import { PlayerController } from './PlayerController';", "import { PlayerController } from './PlayerController';\nimport { GraphicsProbe } from './GraphicsProbe';")
    .replace('  const frames = useRef(0);', '  const frames = useRef(0);\n  const probe = useMemo(() => import.meta.env.DEV ? new GraphicsProbe() : null, [game]);\n  if (import.meta.env.DEV) Object.assign(window, { __graphicsProbe: probe });')
    .replace('  useFrame((_, rawDt) => {', "  useFrame((_, rawDt) => {\n    probe?.frame(rawDt, gl.info.render.triangles, gl.info.render.calls, document.visibilityState === 'visible' && game.hud.ready);");
  fs.writeFileSync(loopPath, loop);
}
fs.writeFileSync(path.join(dest, 'baseline-commit.txt'), `${sha}\n`);
console.log(`Prepared main ${sha.slice(0,7)} at ${dest}`);
console.log('Run its Vite client on 127.0.0.1:5174, then open the working preview /graphics-benchmark.html?baseline=1');
