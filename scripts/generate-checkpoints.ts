/** Rebuild reviewed checkpoint fixtures through the existing real four-bot reducers/physics. */
import { writeFileSync } from 'node:fs';
import { PUZZLES, verifyWithBots, type IslandSave, type ItemState, type SavedPuzzle } from '../packages/shared/src/index';

type Fixture = { puzzle: SavedPuzzle; items: ItemState[] };
const output: Record<string, Fixture> = {};
for (const plugin of PUZZLES.filter((p) => !p.rewardless)) {
  let saved: IslandSave | undefined;
  const result = verifyWithBots(plugin.id, { bots: 4, seed: 3, maxSeconds: 1000, done(sim) { saved = sim.exportSave(); return true; } });
  if (!result.solved || !result.rewardCollected || !saved) throw new Error(`Fixture failed: ${JSON.stringify(result)}`);
  const ids = new Map(saved.items.map((item) => [item.id, `cp:${plugin.id}:${item.id}`]));
  const remap = (value: unknown): unknown => typeof value === 'string' ? ids.get(value) ?? value
    : Array.isArray(value) ? value.map(remap)
    : value && typeof value === 'object' ? Object.fromEntries(Object.entries(value).map(([k, v]) => [k, remap(v)])) : value;
  output[plugin.id] = remap({ puzzle: saved.puzzles[plugin.id], items: saved.items }) as Fixture;
  console.log(plugin.id, result.seconds);
}
for (const [id, sources] of [
  ['hub', ['01-blue-pegboard', '02-green-stilted-switches', '03-yellow-crane-stack', '04-cave-telescope-box']],
  ['red-tower', ['05-gourd-hoop-dunk', '06-checkerboard-button-room', '07-yellow-maze-handoff', '08-train-cannon-catch', '09-mountain-pose-telescopes']],
] as const) {
  let saved: IslandSave | undefined;
  const result = verifyWithBots(id, { bots: 4, seed: 3, maxSeconds: 1200,
    prepare(sim) {
      const geom = sim.puzzles.get(id)!.geom;
      sources.forEach((source, k) => {
        const reward = output[source].items.find((item) => item.id === output[source].puzzle.rewardItemId)!;
        const point = geom.spawns[k % geom.spawns.length];
        // Courier transport only: use the exact real reward, then run every receiver/key interaction.
        sim.spawnItem({ ...reward, x: point.x + (id === 'hub' ? 1.2 : (k - 2) * 1.3), y: point.y + 1,
          z: point.z + (id === 'hub' ? -1.5 - k * 0.2 : 2.5), carriedBy: null, socket: null, resting: true });
      });
    },
    done(sim) { saved = sim.exportSave(); return true; },
  });
  if (!result.solved || !saved) throw new Error(`Progression fixture failed: ${JSON.stringify(result)}`);
  output[id] = { puzzle: saved.puzzles[id], items: saved.items };
  console.log(id, result.seconds);
}
writeFileSync(new URL('../packages/shared/src/fixtures/checkpoint-solves.json', import.meta.url), JSON.stringify(output, null, 2) + '\n');
