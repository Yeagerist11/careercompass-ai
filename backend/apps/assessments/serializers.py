from rest_framework import serializers

from apps.skills.serializers import EvidenceSummarySerializer
from config.api import StrictSerializer

from .models import Assessment, AssessmentAttempt


class CatalogFilter(serializers.Serializer):
    skill_id = serializers.UUIDField(required=False)


class AssessmentSerializer(serializers.ModelSerializer):
    question_count = serializers.IntegerField()
    skill_id = serializers.UUIDField()

    class Meta:
        model = Assessment
        fields = (
            "id",
            "skill_id",
            "title",
            "version",
            "description",
            "question_count",
            "partial_threshold",
            "pass_threshold",
            "duration_minutes",
        )


class Option(serializers.Serializer):
    key = serializers.CharField()
    text = serializers.CharField()


class PublicQuestion(serializers.Serializer):
    id = serializers.UUIDField()
    topic = serializers.CharField()
    prompt = serializers.CharField()
    options = Option(many=True)


class AttemptSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    assessment_id = serializers.UUIDField()
    title = serializers.CharField(source="assessment.title")
    questions = PublicQuestion(source="question_order", many=True)
    strength = serializers.FloatField()

    def get_status(self, attempt) -> str:
        return "expired" if attempt.expired else attempt.status

    class Meta:
        model = AssessmentAttempt
        fields = (
            "id",
            "assessment_id",
            "title",
            "status",
            "questions",
            "total_count",
            "created_at",
            "submitted_at",
            "score",
            "passed",
            "correct_count",
            "strength",
        )


class AnswerInput(StrictSerializer):
    question_id = serializers.UUIDField()
    option_key = serializers.CharField(max_length=20, trim_whitespace=False)


class Submission(StrictSerializer):
    answers = AnswerInput(many=True, min_length=1, max_length=100)

    def validate_answers(self, answers):
        selections = {str(a["question_id"]): a["option_key"] for a in answers}
        if len(selections) != len(answers):
            raise serializers.ValidationError("Each question must appear exactly once.")
        return selections


class Review(PublicQuestion):
    selected_option_key = serializers.CharField()
    correct_option_key = serializers.CharField()
    is_correct = serializers.BooleanField()
    explanation = serializers.CharField()


class TopicResult(serializers.Serializer):
    topic = serializers.CharField()
    correct = serializers.IntegerField()
    total = serializers.IntegerField()


class AttemptResult(serializers.Serializer):
    attempt_id = serializers.UUIDField()
    assessment_id = serializers.UUIDField()
    title = serializers.CharField()
    score = serializers.FloatField()
    correct_count = serializers.IntegerField()
    total_count = serializers.IntegerField()
    passed = serializers.BooleanField()
    strength = serializers.FloatField()
    profile_revision = serializers.IntegerField()
    topic_results = TopicResult(many=True)
    questions = Review(many=True)
    evidence = EvidenceSummarySerializer(allow_null=True)
