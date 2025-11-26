from rest_framework import serializers


class TaskInputSerializer(serializers.Serializer):
    id = serializers.CharField(required=False, allow_blank=True)
    title = serializers.CharField(required=False, allow_blank=True)
    due_date = serializers.DateField(required=False, allow_null=True)
    estimated_hours = serializers.FloatField(required=False, allow_null=True)
    importance = serializers.IntegerField(required=False)
    dependencies = serializers.ListField(
        child=serializers.CharField(), required=False, allow_empty=True
    )


class ScoredTaskSerializer(serializers.Serializer):
    id = serializers.CharField()
    title = serializers.CharField()
    due_date = serializers.CharField(allow_null=True)
    effort = serializers.FloatField(allow_null=True)
    importance = serializers.IntegerField()
    score = serializers.FloatField()
    explanation = serializers.CharField()
    dependencies = serializers.ListField(child=serializers.CharField())


class AnalyzeRequestSerializer(serializers.Serializer):
    tasks = TaskInputSerializer(many=True)
    strategy = serializers.ChoiceField(
        choices=["smart", "fastest", "impact", "deadline"], default="smart"
    )


class AnalyzeResponseSerializer(serializers.Serializer):
    results = ScoredTaskSerializer(many=True)
    cycles = serializers.ListField(child=serializers.ListField(child=serializers.CharField()))


class SuggestResponseSerializer(serializers.Serializer):
    suggestions = ScoredTaskSerializer(many=True)
    cycles = serializers.ListField(child=serializers.ListField(child=serializers.CharField()))
