from typing import Any, Dict, List

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .scoring import ScoredTask, analyze_tasks
from .serializers import (
	AnalyzeRequestSerializer,
	AnalyzeResponseSerializer,
	SuggestResponseSerializer,
)


_LAST_SCORED: List[ScoredTask] = []
_LAST_CYCLES: List[List[str]] = []


@api_view(["POST"])
def analyze_view(request):
	serializer = AnalyzeRequestSerializer(data=request.data)
	serializer.is_valid(raise_exception=True)

	tasks_data: List[Dict[str, Any]] = serializer.validated_data["tasks"]
	strategy: str = serializer.validated_data["strategy"]

	scored, cycles = analyze_tasks(tasks_data, strategy=strategy)

	global _LAST_SCORED, _LAST_CYCLES
	_LAST_SCORED = scored
	_LAST_CYCLES = cycles

	response_serializer = AnalyzeResponseSerializer(
		{"results": [s.__dict__ for s in scored], "cycles": cycles}
	)
	return Response(response_serializer.data, status=status.HTTP_200_OK)


@api_view(["GET"])
def suggest_view(request):
	global _LAST_SCORED, _LAST_CYCLES
	suggestions = _LAST_SCORED[:3]

	response_serializer = SuggestResponseSerializer(
		{
			"suggestions": [s.__dict__ for s in suggestions],
			"cycles": _LAST_CYCLES,
		}
	)
	return Response(response_serializer.data, status=status.HTTP_200_OK)

