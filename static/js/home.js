// Home page: "Print cards" form. Fetches the PDF so errors can be shown on the page
// instead of the browser opening an error document.
(() => {
  const form = document.getElementById("cards-form");
  if (!form) return;
  const modeSelect = document.getElementById("cards-mode");
  const countInput = document.getElementById("cards-count");
  const button = document.getElementById("cards-btn");
  const message = document.getElementById("cards-message");
  const idleLabel = button.textContent;

  function show(text, kind) {
    message.textContent = text;
    message.className = `mt-3 small ${kind === "error" ? "text-danger" : "text-success"}`;
  }

  function filenameFrom(response, fallback) {
    const header = response.headers.get("Content-Disposition") || "";
    const match = header.match(/filename="?([^";]+)"?/);
    return match ? match[1] : fallback;
  }

  function save(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    show("", "info");

    // The server checks the count and explains any problem (shown below).
    const raw = countInput.value.trim();
    button.disabled = true;
    button.textContent = "Generating…";
    const params = new URLSearchParams({ mode: modeSelect.value, count: raw });
    try {
      const response = await fetch(`${form.action}?${params}`);
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        show(body.error || "Couldn't make the PDF — please try again.", "error");
        return;
      }
      const filename = filenameFrom(response, `${modeSelect.value}-bingo-cards-${raw}.pdf`);
      save(await response.blob(), filename);
      show(`Downloaded ${filename}`, "success");
    } catch {
      show("Couldn't make the PDF — please try again.", "error");
    } finally {
      button.disabled = false;
      button.textContent = idleLabel;
    }
  });
})();
