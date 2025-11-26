from datetime import date, timedelta

from django.test import TestCase

from .scoring import TaskInput, analyze_tasks, score_task


class ScoringTests(TestCase):
	def test_past_due_tasks_get_higher_score(self):
		today = date.today()
		past = TaskInput(
			id="1",
			title="Past",
			due_date=today - timedelta(days=1),
			estimated_hours=1,
			importance=5,
			dependencies=[],
		)
		future = TaskInput(
			id="2",
			title="Future",
			due_date=today + timedelta(days=5),
			estimated_hours=1,
			importance=5,
			dependencies=[],
		)
		all_tasks = {"1": past, "2": future}

		past_score, _ = score_task(past, all_tasks, today=today)
		future_score, _ = score_task(future, all_tasks, today=today)

		self.assertGreater(past_score, future_score)

	def test_low_effort_quick_win_boost(self):
		today = date.today()
		quick = TaskInput(
			id="1",
			title="Quick",
			due_date=None,
			estimated_hours=0.5,
			importance=5,
			dependencies=[],
		)
		heavy = TaskInput(
			id="2",
			title="Heavy",
			due_date=None,
			estimated_hours=8,
			importance=5,
			dependencies=[],
		)
		all_tasks = {"1": quick, "2": heavy}

		quick_score, _ = score_task(quick, all_tasks, today=today)
		heavy_score, _ = score_task(heavy, all_tasks, today=today)

		self.assertGreater(quick_score, heavy_score)

	def test_circular_dependencies_are_detected(self):
		raw_tasks = [
			{
				"id": "1",
				"title": "Task 1",
				"due_date": None,
				"estimated_hours": 1,
				"importance": 5,
				"dependencies": ["2"],
			},
			{
				"id": "2",
				"title": "Task 2",
				"due_date": None,
				"estimated_hours": 1,
				"importance": 5,
				"dependencies": ["1"],
			},
		]

		_, cycles = analyze_tasks(raw_tasks, strategy="smart")
		self.assertTrue(cycles)

