/*
 * In-browser game rules for the standalone build, mirroring bingo/game.py.
 *
 * Pure functions: no DOM, no storage. The caller passes in the stored data
 * (or null), the catalogue names, and sources of randomness and time.
 *
 * Stored data shape:
 *   { version: 1,
 *     current: { run, started_at, draws: [{ number, pokemon, drawn_at }] },
 *     past: [ ...finished or discarded games, same shape as current ] }
 * `pokemon` holds the drawn item's name in every mode, so old saved games keep loading.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.LocalGame = api;
})(typeof self !== "undefined" ? self : this, function () {
  const VERSION = 1;

  function pad(n) {
    return String(n).padStart(2, "0");
  }

  // Same shape as Python's datetime.now().isoformat(timespec="seconds").
  function timestamp(date) {
    return (
      `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
      `T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
    );
  }

  function newGame(run, now) {
    return { run, started_at: timestamp(now()), draws: [] };
  }

  function isValidGame(game, names) {
    if (!game || typeof game !== "object") return false;
    if (!Number.isInteger(game.run) || game.run < 1) return false;
    if (!Array.isArray(game.draws) || game.draws.length > names.length) return false;
    const known = new Set(names);
    const seen = new Set();
    return game.draws.every((d, i) => {
      if (!d || d.number !== i + 1 || typeof d.drawn_at !== "string") return false;
      if (!known.has(d.pokemon) || seen.has(d.pokemon)) return false;
      seen.add(d.pokemon);
      return true;
    });
  }

  function parse(raw) {
    if (raw == null) return null;
    if (typeof raw !== "string") return raw;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  }

  function state(data, names) {
    const draws = data.current.draws.map((d) => ({
      number: d.number,
      name: d.pokemon,
      drawn_at: d.drawn_at,
    }));
    const remaining = names.length - draws.length;
    return {
      run: data.current.run,
      draws,
      remaining,
      total: names.length,
      complete: remaining === 0,
    };
  }

  /**
   * Turn stored data (JSON string, object or null) into a valid game.
   * Anything unreadable or not matching the catalogue starts a fresh game;
   * a readable-but-stale current game is kept in `past` rather than lost.
   */
  function load(raw, names, now = () => new Date()) {
    const stored = parse(raw);
    const past =
      stored && stored.version === VERSION && Array.isArray(stored.past) ? stored.past.slice() : [];

    if (stored && stored.version === VERSION && isValidGame(stored.current, names)) {
      const data = { version: VERSION, current: stored.current, past };
      return { data, state: state(data, names), fresh: false };
    }

    if (stored && stored.current && typeof stored.current === "object") past.push(stored.current);
    const lastRun = Math.max(0, ...past.map((g) => (Number.isInteger(g && g.run) ? g.run : 0)));
    const data = { version: VERSION, current: newGame(lastRun + 1, now), past };
    return { data, state: state(data, names), fresh: true };
  }

  /** Draw one not-yet-drawn Pokémon. Returns draw: null when the game is complete. */
  function draw(data, names, random = Math.random, now = () => new Date()) {
    const drawn = new Set(data.current.draws.map((d) => d.pokemon));
    const remaining = names.filter((n) => !drawn.has(n));
    if (remaining.length === 0) return { data, draw: null, state: state(data, names) };

    const index = Math.min(remaining.length - 1, Math.floor(random() * remaining.length));
    const entry = {
      number: data.current.draws.length + 1,
      pokemon: remaining[index],
      drawn_at: timestamp(now()),
    };
    const next = {
      ...data,
      current: { ...data.current, draws: [...data.current.draws, entry] },
    };
    const result = { number: entry.number, name: entry.pokemon, drawn_at: entry.drawn_at };
    return { data: next, draw: result, state: state(next, names) };
  }

  /** Archive the current game and start the next run. A game with no draws is kept as it is. */
  function reset(data, names, now = () => new Date()) {
    if (data.current.draws.length === 0) return { data, state: state(data, names) };
    const next = {
      ...data,
      current: newGame(data.current.run + 1, now),
      past: [...data.past, data.current],
    };
    return { data: next, state: state(next, names) };
  }

  function csvCell(value) {
    const text = String(value);
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  }

  /**
   * The current game as CSV, in the same format as the Flask app's history files.
   * `column` names the middle column: "pokemon", "number" (Classic) or "person" (Bible).
   */
  function toCsv(data, column = "pokemon") {
    const header = ["draw", column, "drawn_at"];
    const rows = [header, ...data.current.draws.map((d) => [d.number, d.pokemon, d.drawn_at])];
    return rows.map((row) => row.map(csvCell).join(",")).join("\r\n") + "\r\n";
  }

  function csvFilename(data) {
    const started = String(data.current.started_at).replace("T", "_").replace(/:/g, "-");
    return `run_${String(data.current.run).padStart(3, "0")}_${started}.csv`;
  }

  return { VERSION, load, draw, reset, toCsv, csvFilename, timestamp };
});
