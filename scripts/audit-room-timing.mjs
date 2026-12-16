#!/usr/bin/env node
// Synthetic two-client timing audit. Run: node --import tsx scripts/audit-room-timing.mjs
// Uses a fresh local room, real semantic actions and shared geometry. No microphones or human solve.
import assert from 'node:assert/strict';
import { Client } from '@colyseus/sdk';
import { createIslandSim, localFrame, liveWindow, ROOM, SIGNAL_LEAD_IN, SIGNAL_FLASH, SnapshotMirror, PROTOCOL_VERSION as protocol } from '../packages/shared/src/index.ts';
const url = process.env.BETA_SERVER_URL ?? 'ws://localhost:2567';
const fixture = createIslandSim({ scatter: false });
const snapshots = new Map(), rooms = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const snap = (r) => snapshots.get(r.sessionId);
const state = (r, id) => snap(r).puzzles[id].state;
const player = (r) => snap(r).players.find((p) => p.id === r.sessionId);
async function until(label, check, ms = 6000) {
  const end = performance.now() + ms;
  while (performance.now() < end) { if (check()) return; await sleep(20); }
  throw Error(`Timed out: ${label}`);
}
async function connect() {
  const a = await new Client(url).create('island', { bots: 0, unlock: true, protocol }); rooms.push(a);
  const b = await new Client(url).joinById(a.roomId, { bots: 0, protocol }); rooms.push(b);
  for (const r of rooms) {
    const mirror = new SnapshotMirror();
    r.onMessage('delta', (d) => { const s = mirror.apply(d); if (s) snapshots.set(r.sessionId, s); });
    r.onMessage('welcome', (full) => snapshots.set(r.sessionId, mirror.reset(full)));
    r.send('ready');
  }
  await until('two snapshots', () => rooms.every((r) => snap(r)?.players.length === 2)); return [a, b];
}
async function move(r, at, yaw = 0) {
  r.send('tf', { ...at, yaw, pitch: 0, speed: 0, vy: 0, grounded: true });
  await until(`transform ${JSON.stringify(at)}`, () => Math.hypot(player(r).x - at.x, player(r).y - at.y, player(r).z - at.z) < 0.02);
}
async function airDrop(r, at) {
  const p = player(r), y = Math.max(p.y, at.y) + 80;
  await move(r, { x: p.x, z: p.z, y }); await move(r, { x: at.x, z: at.z, y }); await move(r, at);
}
async function use(r, id, check) {
  r.send('act', { type: 'interact', target: id }); if (check) await until(id, check); else await sleep(80);
}
const g = (id) => fixture.puzzles.get(id).geom;
const L = (id) => localFrame(g(id).frame);
function nearTime(actual, expected, label, tol = 0.3) {
  assert(Math.abs(actual - expected) < tol, `${label}: ${actual.toFixed(3)} vs ${expected}`);
}
try {
  const [a, b] = await connect();
  const t0 = snap(a).t, wall0 = performance.now(); await sleep(2500);
  const wall = (performance.now() - wall0) / 1000, elapsed = snap(a).t - t0;
  nearTime(elapsed, wall, 'online clock', 0.15); nearTime(snap(b).t, snap(a).t, 'client clocks', 0.11);
  console.log(`PASS clock: ${elapsed.toFixed(3)} sim / ${wall.toFixed(3)} wall seconds, both clients agree`);
  {
    const id = '06-checkerboard-button-room', f = L(id);
    await airDrop(a, f.p(0, 0, 9)); await move(a, f.p(0, 0, 4)); await move(a, f.p(2.7, 0, 4));
    const t = performance.now(); await use(a, 'p06:start', () => state(a, id).phase === 'warn');
    await until('checker live', () => state(a, id).phase === 'live');
    nearTime((performance.now() - t) / 1000, ROOM.warn, 'checker warn');
    nearTime(state(a, id).phaseEnd - state(a, id).phaseStart, liveWindow(2), 'checker live window', 0.001);
    console.log('PASS 06 checkerboard: 1.4 s warning and 6.5 s two-player live window');
  }
  for (const id of ['07-yellow-maze-handoff', '08-train-cannon-catch']) {
    const f = L(id), geom = g(id);
    if (id.startsWith('07')) {
      await airDrop(a, f.p(-6.4, 0, 9.5)); await move(a, f.p(-6.4, 0, 5.3)); await move(a, f.p(-4.6, 0, 4.2));
    } else {
      await airDrop(a, geom.points.stairsFoot); await move(a, geom.points.stairsTop); await move(a, geom.points.crewStand);
      const rack = geom.points.rack; await move(a, { x: rack.x + 0.8, y: rack.y - 0.55, z: rack.z + 0.7 });
    }
    const tid = state(a, id).timerId, item = snap(a).items.find((i) => i.id === tid);
    // Face the physical timer before picking it up.
    let p = player(a); await move(a, p, Math.atan2(-(item.x - p.x), -(item.z - p.z)));
    await use(a, `item:${tid}`, () => player(a).carrying === tid);
    if (id.startsWith('08')) {
      await move(a, geom.points.crewStand); await use(a, 'p08:breech', () => state(a, id).loaded);
      const fire = fixture.interactable('p08:fire'); await move(a, { x: fire.x, y: f.frame.y + 4, z: fire.z + 0.8 });
      await use(a, 'p08:fire', () => state(a, id).firedAt > 0);
    }
    await until('fuse lit', () => snap(a).items.find((i) => i.id === tid).fuseEnd != null);
    const first = snap(a), end = first.items.find((i) => i.id === tid).fuseEnd, w = performance.now();
    await sleep(2200); const second = snap(a), real = (performance.now() - w) / 1000;
    nearTime((end - first.t) - (end - second.t), real, `${id} fuse speed`, 0.18);
    assert.equal(second.items.find((i) => i.id === tid).fuseEnd, end);
    console.log(`PASS ${id.slice(0, 2)} fuse: ${real.toFixed(3)} s wall = ${(second.t - first.t).toFixed(3)} s burned`);
    if (id.startsWith('07')) { a.send('act', { type: 'drop' }); await until('maze reset', () => !player(a).carrying); }
  }
  {
    const id = '11-blue-signal', f = L(id), geom = g(id);
    await airDrop(a, geom.points.gate); await move(a, f.p(-7.4, 0, 0.6));
    await airDrop(b, geom.points.gate); await move(b, geom.points.east);
    const w = performance.now(); await use(a, 'p11:start', () => state(a, id).startAt > 0);
    await until('flash ended', () => state(a, id).answer !== null, 8000);
    nearTime((performance.now() - w) / 1000, SIGNAL_LEAD_IN + SIGNAL_FLASH, 'signal flash');
    console.log('PASS 11 flash: 2 s lead-in + 3.5 s flash, as offline');
  }
  {
    const id = '12-seaside-elevator', f = L(id);
    await airDrop(a, f.p(0, 0, -6)); await move(a, f.p(0, 0, -2.2)); await move(a, f.p(1.5, 0, -2.2));
    const w = performance.now(); await use(a, 'p12:seal', () => state(a, id).door === 'sealed');
    const flash = state(a, id).flashAt;
    await until('five-second seaside flash', () => snap(b).t >= flash + 5, 7000);
    nearTime((performance.now() - w) / 1000, 5, 'seaside flash');
    console.log('PASS 12 flash: 5 s sealed session window, as offline');
    await move(a, f.p(-1.5, 0, -2.2)); await use(a, 'p12:open', () => state(a, id).door === 'open');
    await move(a, f.p(0, 0, -2.2)); await move(a, f.p(0, 0, -6));
  }
  {
    const id = '19-one-way-mirror', f = L(id);
    for (const [r, x] of [[a, -3], [b, 3]]) {
      await airDrop(r, f.p(x, 0, 6.2)); await move(r, f.p(x, 0, 3.2));
    }
    await move(a, f.p(-4.4, 0, 3.2)); await use(a, 'p19:door:a', () => state(a, id).door === 'sealed');
    // Synthetic correct-board fixture: read the target AFTER both chambers seal.
    const targets = state(a, id).targets;
    for (let k = 0; k < targets.length; k++) {
      const tile = snap(a).items.find((it) => it.owner === id && it.kind === 'tablet' && it.symbol === targets[k]);
      const spot = { x: tile.x + 0.5 * Math.cos(f.frame.yaw), y: f.frame.y, z: tile.z + 0.8 * Math.cos(f.frame.yaw) };
      await move(a, spot, Math.atan2(-(tile.x - spot.x), -(tile.z - spot.z)));
      await use(a, `item:${tile.id}`, () => player(a).carrying === tile.id);
      const peg = fixture.interactable(`p19:peg:${k}`), stand = f.p(-4.7, 0, 1.6 - k * 0.8);
      await move(a, stand, Math.atan2(-(peg.x - stand.x), -(peg.z - stand.z)));
      await use(a, peg.id, () => state(a, id).pegs[k] === tile.id);
    }
    await move(a, f.p(-4.8, 0, -2.6)); const w = performance.now();
    await use(a, 'p19:submit', () => state(a, id).evaluator.phase === 'ticking');
    await until('five relays pass', () => state(b, id).solved);
    nearTime((performance.now() - w) / 1000, 2, 'five relays');
    console.log('PASS 19 evaluator: five 0.4 s slots, 2 s wall time, second client sees the pass');
  }
  console.log('PASS timing audit: 7/7 checks with two online clients');
} finally { await Promise.allSettled(rooms.map((r) => r.leave())); }
