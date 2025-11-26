const API_BASE = "http://localhost:8000/api";

const taskForm = document.getElementById("task-form");
const bulkJson = document.getElementById("bulk-json");
const analyzeBtn = document.getElementById("analyze-btn");
const suggestBtn = document.getElementById("suggest-btn");
const resultsEl = document.getElementById("results");
const statusEl = document.getElementById("status");
const strategySelect = document.getElementById("strategy");

let manualTasks = [];
let nextId = 1;

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.classList.toggle("error-text", isError);
}

function parseDependencies(text) {
  if (!text.trim()) return [];
  return text
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
}

taskForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const title = document.getElementById("title").value.trim();
  const dueDate = document.getElementById("due_date").value || null;
  const estimatedHoursValue = document.getElementById("estimated_hours").value;
  const importanceValue = document.getElementById("importance").value;
  const dependenciesText = document.getElementById("dependencies").value;

  if (!title) {
    setStatus("Title is required.", true);
    return;
  }

  const estimated_hours = estimatedHoursValue ? parseFloat(estimatedHoursValue) : null;
  const importance = importanceValue ? parseInt(importanceValue, 10) : null;

  const task = {
    id: String(nextId++),
    title,
    due_date: dueDate,
    estimated_hours: estimated_hours,
    importance: importance,
    dependencies: parseDependencies(dependenciesText),
  };

  manualTasks.push(task);
  setStatus(`Added task "${title}" to list. Total: ${manualTasks.length}`);
  taskForm.reset();
});

function buildPayload() {
  let bulkTasks = [];
  if (bulkJson.value.trim()) {
    try {
      const parsed = JSON.parse(bulkJson.value);
      if (!Array.isArray(parsed)) {
        throw new Error("Bulk JSON must be an array of tasks.");
      }
      bulkTasks = parsed;
    } catch (err) {
      throw new Error("Bulk JSON invalid: " + err.message);
    }
  }
  return [...manualTasks, ...bulkTasks];
}

async function analyzeTasks() {
  let tasks;
  try {
    tasks = buildPayload();
  } catch (err) {
    setStatus(err.message, true);
    return;
  }

  if (!tasks.length) {
    setStatus("Please add tasks via the form or bulk JSON.", true);
    return;
  }

  const strategy = strategySelect.value;
  setStatus("Analyzing tasks...");

  try {
    const res = await fetch(`${API_BASE}/tasks/analyze/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tasks, strategy }),
    });

    if (!res.ok) {
      const text = await res.text();
      throw new Error(text || `Server error (${res.status}).`);
    }

    const data = await res.json();
    renderResults(data.results || []);
    setStatus(`Analyzed ${data.results?.length || 0} tasks.`);
  } catch (err) {
    console.error(err);
    setStatus(err.message || "Failed to analyze tasks.", true);
  }
}

async function fetchSuggestions() {
  setStatus("Fetching suggestions...");
  try {
    const res = await fetch(`${API_BASE}/tasks/suggest/`);
    if (!res.ok) {
      const text = await res.text();
      throw new Error(text || `Server error (${res.status}).`);
    }
    const data = await res.json();
    renderResults(data.suggestions || []);
    setStatus(`Showing top ${data.suggestions?.length || 0} suggestions.`);
  } catch (err) {
    console.error(err);
    setStatus(err.message || "Failed to fetch suggestions.", true);
  }
}

function classifyPriority(score) {
  if (score >= 75) return "high";
  if (score >= 40) return "medium";
  return "low";
}

function renderResults(items) {
  resultsEl.innerHTML = "";
  if (!items.length) {
    resultsEl.textContent = "No results.";
    return;
  }

  for (const item of items) {
    const card = document.createElement("div");
    card.className = "task-card";

    const header = document.createElement("div");
    header.className = "task-header";

    const titleEl = document.createElement("div");
    titleEl.textContent = item.title || "(untitled task)";

    const chip = document.createElement("span");
    const level = classifyPriority(item.score ?? 0);
    chip.className = `priority-chip priority-${level}`;
    chip.textContent = `${level.toUpperCase()} • ${Math.round(item.score ?? 0)}`;

    header.appendChild(titleEl);
    header.appendChild(chip);

    const meta = document.createElement("div");
    meta.className = "task-meta";
    const due = item.due_date || "—";
    const effort = item.effort ?? item.estimated_hours ?? "—";
    const importance = item.importance ?? "—";

    meta.innerHTML = `
      <span>Due: <strong>${due}</strong></span>
      <span>Effort: <strong>${effort}</strong> h</span>
      <span>Importance: <strong>${importance}</strong></span>
    `;

    const expl = document.createElement("div");
    expl.className = "task-explanation";
    expl.textContent = item.explanation || "No explanation provided.";

    card.appendChild(header);
    card.appendChild(meta);
    card.appendChild(expl);

    resultsEl.appendChild(card);
  }
}

analyzeBtn.addEventListener("click", () => {
  analyzeTasks();
});

suggestBtn.addEventListener("click", () => {
  fetchSuggestions();
});
