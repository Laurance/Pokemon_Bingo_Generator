import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const LocalGame = require("../../static/js/local-game.js");

const NAMES = ["Pikachu", "Eevee", "Togepi", "Vulpix"];

// Starts at 2026-10-11 15:30:00 local time and advances one second per call.
function fakeClock() {
  let t = new Date(2026, 9, 11, 15, 30, 0).getTime();
  return () => {
    const d = new Date(t);
    t += 1000;
    return d;
  };
}

const first = () => 0; // always pick the first remaining name

function drawN(data, n, random = first, now = fakeClock()) {
  let result = { data };
  for (let i = 0; i < n; i++) result = LocalGame.draw(result.data, NAMES, random, now);
  return result;
}

test("empty storage starts run 1 with nothing drawn", () => {
  const { state, fresh } = LocalGame.load(null, NAMES, fakeClock());
  assert.equal(fresh, true);
  assert.deepEqual(state, { run: 1, draws: [], remaining: 4, total: 4, complete: false });
});

test("drawing every Pokémon picks each once, then refuses", () => {
  const { data } = LocalGame.load(null, NAMES, fakeClock());
  const random = () => 0.99; // last remaining name each time
  const { data: done, state } = drawN(data, 4, random);
  assert.deepEqual(state.draws.map((d) => d.name).sort(), [...NAMES].sort());
  assert.equal(state.complete, true);
  assert.equal(state.remaining, 0);

  const again = LocalGame.draw(done, NAMES, random, fakeClock());
  assert.equal(again.draw, null);
  assert.equal(again.data, done);
});

test("picks only from names not yet drawn", () => {
  const { data } = LocalGame.load(null, NAMES, fakeClock());
  const one = LocalGame.draw(data, NAMES, first, fakeClock());
  assert.equal(one.draw.name, "Pikachu");
  const two = LocalGame.draw(one.data, NAMES, first, fakeClock());
  assert.equal(two.draw.name, "Eevee");
});

test("random() returning 1 never indexes past the end", () => {
  const { data } = LocalGame.load(null, NAMES, fakeClock());
  const { draw } = LocalGame.draw(data, NAMES, () => 1, fakeClock());
  assert.equal(draw.name, "Vulpix");
});

test("draw numbers count up and timestamps match the Python format", () => {
  const now = fakeClock();
  const { data } = LocalGame.load(null, NAMES, now);
  const { state } = drawN(data, 2, first, now);
  assert.deepEqual(
    state.draws.map((d) => [d.number, d.drawn_at]),
    [
      [1, "2026-10-11T15:30:01"],
      [2, "2026-10-11T15:30:02"],
    ],
  );
});

test("reset archives the current game and starts the next run", () => {
  const now = fakeClock();
  const { data } = LocalGame.load(null, NAMES, now);
  const played = drawN(data, 2, first, now).data;
  const once = LocalGame.reset(played, NAMES, now);
  assert.equal(once.state.run, 2);
  assert.deepEqual(once.state.draws, []);
  assert.equal(once.data.past.length, 1);
  assert.equal(once.data.past[0].draws.length, 2);

  const twice = LocalGame.reset(drawN(once.data, 1, first, now).data, NAMES, now);
  assert.equal(twice.state.run, 3);
  assert.equal(twice.data.past.length, 2);
});

test("reset with nothing drawn keeps the same game", () => {
  const now = fakeClock();
  const { data } = LocalGame.load(null, NAMES, now);
  const result = LocalGame.reset(data, NAMES, now);
  assert.equal(result.data, data);
  assert.equal(result.state.run, 1);
  assert.equal(result.data.past.length, 0);
});

test("a stored game survives a round trip through JSON", () => {
  const now = fakeClock();
  const played = drawN(LocalGame.load(null, NAMES, now).data, 3, first, now).data;
  const reloaded = LocalGame.load(JSON.stringify(played), NAMES, now);
  assert.equal(reloaded.fresh, false);
  assert.deepEqual(
    reloaded.state.draws.map((d) => d.name),
    ["Pikachu", "Eevee", "Togepi"],
  );
});

test("a stored game naming an unknown Pokémon starts fresh and keeps the old game", () => {
  const now = fakeClock();
  const played = drawN(LocalGame.load(null, NAMES, now).data, 2, first, now).data;
  const smaller = ["Eevee", "Togepi", "Vulpix"]; // Pikachu removed in a rebuild
  const { state, data, fresh } = LocalGame.load(JSON.stringify(played), smaller, now);
  assert.equal(fresh, true);
  assert.equal(state.run, 2);
  assert.deepEqual(state.draws, []);
  assert.equal(state.total, 3);
  assert.equal(data.past.at(-1).draws.length, 2);
});

for (const [label, raw] of [
  ["malformed JSON", "{not json"],
  ["wrong version", JSON.stringify({ version: 99, current: { run: 1, draws: [] }, past: [] })],
  [
    "duplicate name",
    JSON.stringify({
      version: 1,
      current: {
        run: 1,
        started_at: "x",
        draws: [
          { number: 1, pokemon: "Eevee", drawn_at: "a" },
          { number: 2, pokemon: "Eevee", drawn_at: "b" },
        ],
      },
      past: [],
    }),
  ],
  [
    "out-of-order numbers",
    JSON.stringify({
      version: 1,
      current: { run: 1, started_at: "x", draws: [{ number: 2, pokemon: "Eevee", drawn_at: "a" }] },
      past: [],
    }),
  ],
  ["a non-object", JSON.stringify(42)],
]) {
  test(`${label} starts a fresh game without throwing`, () => {
    const { state, fresh } = LocalGame.load(raw, NAMES, fakeClock());
    assert.equal(fresh, true);
    assert.deepEqual(state.draws, []);
    assert.equal(state.complete, false);
  });
}

test("CSV export matches the Flask history format", () => {
  const now = fakeClock();
  const played = drawN(LocalGame.load(null, NAMES, now).data, 2, first, now).data;
  assert.equal(
    LocalGame.toCsv(played),
    "draw,pokemon,drawn_at\r\n1,Pikachu,2026-10-11T15:30:01\r\n2,Eevee,2026-10-11T15:30:02\r\n",
  );
  assert.equal(LocalGame.csvFilename(played), "run_001_2026-10-11_15-30-00.csv");
});

test("CSV export quotes names containing commas or quotes", () => {
  const names = ['Mr. Mime, Jr.', 'Say "hi"'];
  const now = fakeClock();
  let { data } = LocalGame.load(null, names, now);
  data = LocalGame.draw(data, names, first, now).data;
  data = LocalGame.draw(data, names, first, now).data;
  const lines = LocalGame.toCsv(data).split("\r\n");
  assert.equal(lines[1], '1,"Mr. Mime, Jr.",2026-10-11T15:30:01');
  assert.equal(lines[2], '2,"Say ""hi""",2026-10-11T15:30:02');
});

test("CSV export uses the mode's column name (Classic: number)", () => {
  const names = ["B 1", "I 16", "O 75"];
  const now = fakeClock();
  const played = LocalGame.draw(LocalGame.load(null, names, now).data, names, first, now).data;
  assert.equal(
    LocalGame.toCsv(played, "number"),
    "draw,number,drawn_at\r\n1,B 1,2026-10-11T15:30:01\r\n",
  );
});
