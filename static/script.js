const form = document.getElementById("upload-form");
const loadingEl = document.getElementById("loading");
const resultEl = document.getElementById("result");
const errorEl = document.getElementById("error");
const submitBtn = document.getElementById("submit-btn");

const LABEL_CLASS_MAP = {
  "Likely Genuine": "badge-genuine",
  "Possibly AI-Generated": "badge-ai",
  "Likely Altered / Tampered": "badge-altered",
  "Likely Fake": "badge-fake",
};

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const fileInput = document.getElementById("certificate");
  if (!fileInput.files.length) return;

  resultEl.classList.add("hidden");
  errorEl.classList.add("hidden");
  loadingEl.classList.remove("hidden");
  submitBtn.disabled = true;

  const formData = new FormData();
  formData.append("certificate", fileInput.files[0]);

  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      body: formData,
    });
    const data = await res.json();

    loadingEl.classList.add("hidden");
    submitBtn.disabled = false;

    if (!res.ok) {
      errorEl.textContent = data.error || "Something went wrong.";
      errorEl.classList.remove("hidden");
      return;
    }

    renderResult(data);
  } catch (err) {
    loadingEl.classList.add("hidden");
    submitBtn.disabled = false;
    errorEl.textContent = "Could not reach the server. Is app.py running?";
    errorEl.classList.remove("hidden");
  }
});

function renderResult(data) {
  const labelEl = document.getElementById("verdict-label");
  labelEl.textContent = data.verdict;
  labelEl.className = LABEL_CLASS_MAP[data.verdict] || "";

  document.getElementById("confidence").textContent =
    `Confidence: ${(data.confidence * 100).toFixed(0)}%`;
  document.getElementById("summary").textContent = data.summary;

  const signalsEl = document.getElementById("signals");
  signalsEl.innerHTML = "";

  const signalOrder = [
    ["ela", "Error Level Analysis (image tampering)"],
    ["copy_move", "Copy-Move Forgery Check"],
    ["metadata", "Metadata / EXIF Check"],
    ["text_verification", "Certificate Text Verification"],
  ];

  signalOrder.forEach(([key, title]) => {
    const sig = data.signals[key];
    if (!sig) return;

    const card = document.createElement("div");
    card.className = "signal-card";

    const scoreText = sig.score === null || sig.score === undefined
      ? "N/A"
      : `${(sig.score * 100).toFixed(0)}% suspicious`;

    let flagsHtml = "";
    if (sig.flags && sig.flags.length) {
      flagsHtml = "<ul>" + sig.flags.map(f => `<li>${escapeHtml(f)}</li>`).join("") + "</ul>";
    } else {
      flagsHtml = "<p style='margin:4px 0 0 0; font-size:13px; color:#777;'>No issues flagged.</p>";
    }

    card.innerHTML = `<h4>${title} — ${scoreText}</h4>${flagsHtml}`;
    signalsEl.appendChild(card);
  });

  resultEl.classList.remove("hidden");
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}
