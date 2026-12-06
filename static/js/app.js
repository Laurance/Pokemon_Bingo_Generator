(() => {
  const FRAME_MS = 100;
  const FRAMES = 30; // ~3 seconds

  const data = JSON.parse(document.getElementById("bingo-data").textContent);
  const catalogue = data.catalogue;
  let busy = false;

  const el = (id) => document.getElementById(id);
  const generateBtn = el("generate-btn");
  const resetBtn = el("reset-btn");
  const resetConfirmBtn = el("reset-confirm-btn");
  const downloadBtn = el("download-btn"); // standalone build only
  const stageImg = el("stage-img");
  const stageText = el("stage-text");
  const stagePlaceholder = el("stage-placeholder");
  const stageName = el("stage-name");
  const historyList = el("history-list");
  const resetModal = bootstrap.Modal.getOrCreateInstance(el("reset-modal"));

  // Where draws happen: the Flask server, or this browser (standalone build).
  // Both hand the UI the same state shape:
  // { run, draws: [{ number, name, image, drawn_at }], remaining, total, complete }.
  function serverSource(initialState) {
    async function post(url) {
      const response = await fetch(url, { method: "POST" });
      const body = await response.json().catch(() => ({}));
      return { response, body };
    }
    return {
      state: initialState,
      persistent: true,
      async draw() {
        const { response, body } = await post(data.api.draw);
        if (response.status === 409 && body.state) return { draw: null, state: body.state };
        if (!response.ok) throw new Error(body.error || `Draw failed (${response.status})`);
        return body;
      },
      async reset() {
        const { response, body } = await post(data.api.reset);
        if (!response.ok) throw new Error(body.error || `Reset failed (${response.status})`);
        return body;
      },
    };
  }

  function localSource() {
    const KEY = data.storage_key;
    const names = catalogue.map((p) => p.name);
    const images = new Map(catalogue.map((p) => [p.name, p.image]));
    const withImage = (d) => ({ ...d, image: images.get(d.name) });
    const view = (s) => ({ ...s, draws: s.draws.map(withImage) });
    const random = () => crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32;

    let memory = null; // fallback when browser storage is blocked
    let storageOk = true;
    function read() {
      if (storageOk) {
        try {
          return localStorage.getItem(KEY);
        } catch {
          storageOk = false;
        }
      }
      return memory;
    }
    function write(game) {
      memory = JSON.stringify(game);
      if (!storageOk) return;
      try {
        localStorage.setItem(KEY, memory);
      } catch {
        storageOk = false;
      }
    }
    // Re-read before every change so two open copies of the page never repeat a Pokémon.
    function load() {
      const loaded = LocalGame.load(read(), names);
      if (loaded.fresh) write(loaded.data);
      return loaded;
    }

    return {
      state: view(load().state),
      get persistent() {
        return storageOk;
      },
      async draw() {
        const result = LocalGame.draw(load().data, names, random);
        if (result.draw) write(result.data);
        return { draw: result.draw && withImage(result.draw), state: view(result.state) };
      },
      async reset() {
        const result = LocalGame.reset(load().data, names);
        write(result.data);
        return view(result.state);
      },
      csv() {
        const game = load().data;
        return {
          text: LocalGame.toCsv(game, data.history_column),
          filename: LocalGame.csvFilename(game),
        };
      },
    };
  }

  const source = data.mode === "standalone" ? localSource() : serverSource(data.state);
  let state = source.state;

  // Preload every image so the shuffle doesn't flicker on first use.
  catalogue.forEach((item) => {
    if (item.image) new Image().src = item.image;
  });

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  function shuffled(items) {
    const copy = items.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  // `item` is a Pokémon or person with a picture, or a Classic number ("B 12") without one.
  function showStage(item, { shuffling = false } = {}) {
    if (!item) {
      stageImg.classList.add("d-none");
      stageText.classList.add("d-none");
      stagePlaceholder.classList.remove("d-none");
      stageName.textContent = state.complete ? "" : "Press Generate to draw";
      stageName.classList.add("shuffling");
      return;
    }
    stagePlaceholder.classList.add("d-none");
    if (item.image) {
      stageImg.src = item.image;
      stageImg.alt = shuffling ? "" : item.name;
      stageImg.classList.remove("d-none");
      stageText.classList.add("d-none");
    } else {
      stageText.textContent = item.name;
      stageText.classList.toggle("shuffling", shuffling);
      stageText.classList.remove("d-none");
      stageImg.classList.add("d-none");
    }
    stageName.textContent = shuffling ? "…" : item.name;
    stageName.classList.toggle("shuffling", shuffling);
  }

  function historyItem(draw) {
    const li = document.createElement("li");
    li.className = "list-group-item";
    const number = document.createElement("span");
    number.className = "draw-number";
    number.textContent = draw.number;
    let img;
    if (draw.image) {
      img = document.createElement("img");
      img.src = draw.image;
      img.alt = "";
    } else {
      img = document.createElement("span");
      img.className = "history-text";
      img.setAttribute("aria-hidden", "true");
      img.textContent = draw.name;
    }
    const name = document.createElement("span");
    name.className = "fw-semibold";
    name.textContent = draw.name;
    li.append(number, img, name);
    return li;
  }

  function renderHistory({ highlightNewest = false } = {}) {
    historyList.replaceChildren(...state.draws.slice().reverse().map(historyItem));
    if (highlightNewest && historyList.firstChild) {
      historyList.firstChild.classList.add("just-drawn");
      historyList.scrollTop = 0;
    }
    el("history-count").textContent = state.draws.length;
    el("history-empty").classList.toggle("d-none", state.draws.length > 0);
    historyList.classList.toggle("d-none", state.draws.length === 0);
  }

  function renderStatus() {
    const drawn = state.draws.length;
    el("game-status").textContent = state.complete
      ? `Game ${state.run} · all ${state.total} drawn — reset to play again`
      : `Game ${state.run} · ${drawn} of ${state.total} drawn`;
  }

  function renderButtons() {
    generateBtn.disabled = busy || state.complete;
    // Nothing drawn yet: there is nothing to reset.
    resetBtn.disabled = busy || state.draws.length === 0;
    resetConfirmBtn.disabled = busy || state.draws.length === 0;
    if (downloadBtn) downloadBtn.disabled = busy || state.draws.length === 0;
    generateBtn.textContent = state.complete ? "All drawn" : "Generate";
  }

  function renderStorageNotice() {
    const notice = el("storage-notice");
    if (notice) notice.classList.toggle("d-none", source.persistent);
  }

  function render() {
    renderHistory();
    renderStatus();
    renderButtons();
    renderStorageNotice();
    showStage(state.draws[state.draws.length - 1]);
  }

  function showError(message) {
    const box = el("error");
    box.textContent = message;
    box.classList.toggle("d-none", !message);
  }

  async function generate() {
    if (busy || state.complete) return;
    busy = true;
    renderButtons();
    showError("");
    try {
      const result = await source.draw();
      if (!result.draw) {
        state = result.state;
        render();
        return;
      }

      // The pick is already made and saved; this is presentation only.
      const order = shuffled(catalogue);
      for (let frame = 0; frame < FRAMES; frame++) {
        showStage(order[frame % order.length], { shuffling: true });
        await sleep(FRAME_MS);
      }
      state = result.state;
      showStage(result.draw);
      renderHistory({ highlightNewest: true });
      renderStatus();
    } catch (err) {
      showError(err.message || "Something went wrong. Refresh the page to see the current game.");
    } finally {
      busy = false;
      renderButtons();
      renderStorageNotice();
    }
  }

  async function reset() {
    if (busy || state.draws.length === 0) return;
    busy = true;
    renderButtons();
    showError("");
    try {
      state = await source.reset();
    } catch (err) {
      showError(err.message || "Reset failed.");
    } finally {
      busy = false;
      resetModal.hide();
      render();
    }
  }

  function downloadHistory() {
    const { text, filename } = source.csv();
    const url = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  generateBtn.addEventListener("click", generate);
  resetConfirmBtn.addEventListener("click", reset);
  if (downloadBtn) downloadBtn.addEventListener("click", downloadHistory);
  render();
})();
