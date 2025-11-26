from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple


@dataclass
class TaskInput:
    id: str
    title: str
    due_date: Optional[date]
    estimated_hours: Optional[float]
    importance: int
    dependencies: List[str]


@dataclass
class ScoredTask:
    id: str
    title: str
    due_date: Optional[str]
    effort: Optional[float]
    importance: int
    score: float
    explanation: str
    dependencies: List[str]


class CircularDependencyError(Exception):
    pass


def parse_task(raw: Dict[str, Any]) -> TaskInput:
    task_id = str(raw.get("id") or raw.get("pk") or raw.get("title") or "")
    title = str(raw.get("title") or "")

    raw_due = raw.get("due_date")
    parsed_due: Optional[date] = None
    if raw_due:
        try:
            parsed_due = datetime.strptime(str(raw_due), "%Y-%m-%d").date()
        except ValueError:
            parsed_due = None

    raw_hours = raw.get("estimated_hours")
    try:
        estimated_hours = float(raw_hours) if raw_hours is not None and raw_hours != "" else None
    except (TypeError, ValueError):
        estimated_hours = None

    raw_importance = raw.get("importance")
    try:
        importance = int(raw_importance)
    except (TypeError, ValueError):
        importance = 5
    importance = max(1, min(10, importance))

    deps_raw = raw.get("dependencies") or []
    if isinstance(deps_raw, str):
        deps = [d.strip() for d in deps_raw.split(",") if d.strip()]
    elif isinstance(deps_raw, Iterable):
        deps = [str(d) for d in deps_raw]
    else:
        deps = []

    return TaskInput(
        id=task_id,
        title=title or f"Task {task_id or '?'}",
        due_date=parsed_due,
        estimated_hours=estimated_hours,
        importance=importance,
        dependencies=deps,
    )


def _days_until(d: Optional[date], today: Optional[date] = None) -> Optional[int]:
    if d is None:
        return None
    if today is None:
        today = date.today()
    return (d - today).days


def detect_cycles(tasks: Dict[str, TaskInput]) -> List[List[str]]:
    visited: Set[str] = set()
    stack: Set[str] = set()
    cycles: List[List[str]] = []

    def dfs(node: str, path: List[str]) -> None:
        if node in stack:
            cycle_start = path.index(node)
            cycles.append(path[cycle_start:] + [node])
            return
        if node in visited:
            return
        visited.add(node)
        stack.add(node)
        for dep in tasks.get(node, TaskInput(node, node, None, None, 5, [])).dependencies:
            if dep in tasks:
                dfs(dep, path + [dep])
        stack.remove(node)

    for tid in tasks.keys():
        if tid not in visited:
            dfs(tid, [tid])

    return cycles


def score_task(
    task: TaskInput,
    all_tasks: Dict[str, TaskInput],
    strategy: str = "smart",
    today: Optional[date] = None,
) -> Tuple[float, str]:
    if today is None:
        today = date.today()

    days = _days_until(task.due_date, today)
    if days is None:
        urgency_raw = 0.4
        urgency_reason = "No due date; treated as medium urgency."
    else:
        if days < 0:
            urgency_raw = 1.2
            urgency_reason = "Past due; strong urgency boost."
        elif days == 0:
            urgency_raw = 1.0
            urgency_reason = "Due today; high urgency."
        elif days <= 3:
            urgency_raw = 0.85
            urgency_reason = "Due soon (≤3 days)."
        elif days <= 7:
            urgency_raw = 0.6
            urgency_reason = "Due within a week."
        elif days <= 30:
            urgency_raw = 0.4
            urgency_reason = "Due within a month."
        else:
            urgency_raw = 0.2
            urgency_reason = "Far in the future; low urgency."

    importance_norm = task.importance / 10.0

    if task.estimated_hours is None or task.estimated_hours <= 0:
        effort_factor = 0.7
        effort_reason = "Effort unknown; treated as moderate."
    elif task.estimated_hours <= 1:
        effort_factor = 1.0
        effort_reason = "Quick win (≤1h)."
    elif task.estimated_hours <= 3:
        effort_factor = 0.9
        effort_reason = "Moderate effort (1–3h)."
    elif task.estimated_hours <= 6:
        effort_factor = 0.7
        effort_reason = "Larger task (3–6h)."
    else:
        effort_factor = 0.5
        effort_reason = "Very large task (>6h)."

    blocks_count = sum(1 for t in all_tasks.values() if task.id in t.dependencies)
    dep_factor = 1.0 + min(blocks_count, 5) * 0.08
    dep_reason = (
        "Blocks many tasks; strong dependency boost." if blocks_count >= 3
        else "Blocks some tasks; mild dependency boost." if blocks_count > 0
        else "Blocks no other tasks."
    )

    if strategy == "fastest":
        w_urg, w_imp, w_eff, w_dep = 0.2, 0.25, 0.4, 0.15
        strat_label = "Fastest Wins"
    elif strategy == "impact":
        w_urg, w_imp, w_eff, w_dep = 0.2, 0.55, 0.1, 0.15
        strat_label = "High Impact"
    elif strategy == "deadline":
        w_urg, w_imp, w_eff, w_dep = 0.55, 0.25, 0.05, 0.15
        strat_label = "Deadline Driven"
    else:
        w_urg, w_imp, w_eff, w_dep = 0.35, 0.35, 0.15, 0.15
        strat_label = "Smart Balance"

    base_score = (
        w_urg * urgency_raw
        + w_imp * importance_norm
        + w_eff * effort_factor
        + w_dep * dep_factor
    )

    score = max(0.0, min(1.5, base_score)) * 100.0

    explanation = (
        f"Strategy: {strat_label}. "
        f"Urgency: {urgency_reason} "
        f"Importance: rated {task.importance}/10. "
        f"Effort: {effort_reason} "
        f"Dependencies: {dep_reason}"
    )

    return score, explanation


def analyze_tasks(raw_tasks: List[Dict[str, Any]], strategy: str = "smart") -> Tuple[List[ScoredTask], List[List[str]]]:
    parsed = [parse_task(r) for r in raw_tasks]
    tasks_by_id: Dict[str, TaskInput] = {t.id or str(i): t for i, t in enumerate(parsed)}

    cycles = detect_cycles(tasks_by_id)

    scored: List[ScoredTask] = []
    for t in parsed:
        score, expl = score_task(t, tasks_by_id, strategy=strategy)
        scored.append(
            ScoredTask(
                id=t.id,
                title=t.title,
                due_date=t.due_date.isoformat() if t.due_date else None,
                effort=t.estimated_hours,
                importance=t.importance,
                score=score,
                explanation=expl,
                dependencies=t.dependencies,
            )
        )

    scored.sort(key=lambda x: x.score, reverse=True)
    return scored, cycles
