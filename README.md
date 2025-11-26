# Smart Task Analyzer

Smart Task Analyzer is a mini-application that analyzes, scores, and prioritizes tasks using a configurable algorithm. It consists of a Django REST backend and a lightweight HTML/CSS/JavaScript frontend.

## Setup & Installation

### Backend (Django)

Requirements: Python 3.8+, SQLite (bundled), pip.

From the `backend` folder:

```bash
cd "backend"
python -m venv .venv
source .venv/Scripts/activate  # On Windows bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

The API will be available at `http://localhost:8000/api/tasks/`.

### Frontend

The frontend is a static bundle under `frontend/`.

For quick local use, you can open `frontend/index.html` directly in a browser, or serve it with a simple HTTP server (recommended for CORS control).

```bash
cd "frontend"
python -m http.server 8080
```

Then visit `http://localhost:8080`.

Ensure the backend is running at `http://localhost:8000`.

## Scoring Algorithm

The core logic lives in `backend/tasks/scoring.py`. Each raw task is normalized into a `TaskInput` structure with:

- `title` (string)
- `due_date` (date, parsed from `YYYY-MM-DD` or treated as unknown)
- `estimated_hours` (float, optional)
- `importance` (1–10, clamped)
- `dependencies` (list of task IDs as strings)

Tasks are scored by `score_task`, which combines four primary dimensions:

1. **Urgency** – based on how close the due date is relative to “today”. Past‑due tasks get a strong boost, tasks due today or within a few days get high urgency, while tasks far in the future are penalized. Tasks without a due date are treated as medium urgency. This maps to an internal urgency factor between roughly 0.2 and 1.2.
2. **Importance** – direct mapping of the user’s 1–10 rating into a 0.1–1.0 importance factor. Highly important tasks naturally float to the top even if urgency is lower.
3. **Effort** – low‑effort “quick wins” (≤1 hour) get the highest effort factor, moderate tasks get a slight penalty, and very large tasks (>6 hours) receive a stronger penalty. This encourages users to clear valuable but small tasks quickly.
4. **Dependencies** – each task is analyzed in the context of the whole set. For any given task, we count how many other tasks list it as a dependency. Tasks that unblock many others receive a dependency multiplier, giving them priority even if they are otherwise moderate on urgency or effort.

The final score is a weighted combination of these factors:

$$score = 100 \cdot \mathrm{clip}_{[0,1.5]}(w_u U + w_i I + w_e E + w_d D)$$

Where $U$ is urgency, $I$ is importance, $E$ is effort, and $D$ is the dependency factor; weights $(w_u, w_i, w_e, w_d)$ depend on the selected strategy. The result is clipped to avoid runaway values and then scaled to a 0–150 range, where higher scores indicate higher priority.

The algorithm is **strategy‑aware** via the `strategy` parameter:

- **Smart Balance (`smart`)** – balanced weighting of urgency and importance, with moderate consideration for effort and dependencies.
- **Fastest Wins (`fastest`)** – heavier weight on low effort so quick tasks bubble to the top, with secondary influence from importance and dependencies.
- **High Impact (`impact`)** – emphasizes importance above all, but still considers urgency and whether a task unblocks others.
- **Deadline Driven (`deadline`)** – prioritizes due dates and past‑due items, giving less emphasis to effort while still accounting for impact and dependencies.

Circular dependencies are detected by running a depth‑first search on the dependency graph. Any detected cycles are returned alongside the scored tasks so the UI can warn the user that some tasks are mutually blocking and may require manual resolution.

The algorithm is defensive: invalid dates, missing hours, or malformed dependencies are handled gracefully by normalizing to reasonable defaults instead of failing.

## Design Decisions

- **Stateless analysis API** – `POST /api/tasks/analyze/` accepts a raw list of tasks without persisting them to the database. This makes the system easy to integrate with other tools and avoids premature modeling of user accounts or projects.
- **Lightweight scoring core** – The scoring logic is completely isolated in `tasks/scoring.py` with pure functions and simple dataclasses. This makes it easy to test, reason about, or replace with a more advanced model later.
- **Configurable strategies** – Strategies are implemented as different weight vectors over the same factors, keeping the system simple while still allowing distinct behavior for “Fastest Wins”, “High Impact”, “Deadline Driven”, and “Smart Balance”.
- **Simple in‑memory suggestions** – `GET /api/tasks/suggest/` serves the top three tasks from the last analysis run using an in‑memory cache. This avoids stateful persistence while still delivering a convenient “What should I do next?” endpoint.
- **Vanilla frontend** – The frontend uses plain HTML, CSS, and JavaScript, so it can be hosted anywhere and does not require a build step.

## Edge Cases Considered

- Missing or invalid `due_date` values (ignored and treated as medium urgency).
- Missing or non‑numeric `estimated_hours` (treated as medium effort).
- Out‑of‑range `importance` values (clamped to 1–10, with a default of 5).
- Empty or malformed `dependencies` fields (normalized to an empty list).
- Past‑due and same‑day tasks, including significant boosts for overdue work.
- Circular dependencies, which are detected and returned as cycles alongside results.

## Time Breakdown (approximate)

- 45–60 min – Project scaffolding (Django + frontend) and environment setup.
- 60–75 min – Scoring algorithm design and implementation.
- 30–45 min – API endpoints, serializers, and wiring.
- 30–45 min – Frontend UI, interactions, and error handling.
- 20–30 min – Unit tests and documentation polish.

## Bonus Features

This implementation focuses on the core requirements. Potential bonus features (not yet implemented) include:

- Circular dependency graph visualization in the frontend.
- Holiday/weekend‑aware urgency adjustments.
- An Eisenhower matrix view of tasks (urgent/important quadrants).
- Feedback‑driven learning that adapts scoring weights based on user choices.

## Future Improvements

- Persist tasks and strategies using the `Task` model, enabling multi‑session workflows and richer analytics.
- Add more granular explanations, including numeric breakdowns of each factor and its contribution to the final score.
- Extend the API with batch strategy comparisons (e.g., how the ranking changes under different modes).
- Introduce authentication and per‑user task sets for multi‑user scenarios.
- Add more unit tests, including property‑based tests for random dependency graphs and extreme parameter values.
