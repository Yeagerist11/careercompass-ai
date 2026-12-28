from decimal import ROUND_HALF_UP, Decimal
from random import SystemRandom

from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.profiles import services as profiles
from apps.skills.models import CandidateSkill
from config.api import Conflict, StrictSerializer

from .models import Assessment, AssessmentAnswer, AssessmentAttempt
from .serializers import AssessmentSerializer, AttemptResult, AttemptSerializer, CatalogFilter, Submission


def catalog():
    return (
        Assessment.objects.filter(active=True, skill__active=True)
        .annotate(question_count=Count("questions"))
        .filter(question_count__gt=0)
        .order_by("title", "-version")
    )


class Catalog(generics.ListAPIView):
    serializer_class = AssessmentSerializer

    @extend_schema(parameters=[CatalogFilter])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = CatalogFilter(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return catalog().filter(**params.validated_data)


def owned(user):
    return AssessmentAttempt.objects.filter(profile__user=user).select_related("assessment")


def public_questions(assessment):
    rng = SystemRandom()
    questions = []
    for q in assessment.questions.all():
        options = [{"key": o["key"], "text": o["text"]} for o in q.options]
        rng.shuffle(options)
        questions.append({"id": str(q.pk), "topic": q.topic, "prompt": q.prompt, "options": options})
    rng.shuffle(questions)
    return questions


class Start(APIView):
    @extend_schema(request=StrictSerializer, responses={200: AttemptSerializer, 201: AttemptSerializer})
    @transaction.atomic
    def post(self, request, pk):
        StrictSerializer(data=request.data).is_valid(raise_exception=True)
        profile = profiles.lock_profile(request.user)
        assessment = get_object_or_404(catalog(), pk=pk)
        current = owned(request.user).filter(assessment=assessment, status="started").first()
        if current:
            if not current.expired:
                return Response(AttemptSerializer(current).data)
            current.status = "expired"
            current.save(update_fields=["status", "updated_at"])
        questions = public_questions(assessment)
        attempt = AssessmentAttempt.objects.create(
            profile=profile, assessment=assessment, question_order=questions, total_count=len(questions)
        )
        return Response(AttemptSerializer(attempt).data, status=201)


class History(generics.ListAPIView):
    serializer_class = AttemptSerializer

    def get_queryset(self):
        return owned(self.request.user)


class Detail(APIView):
    @extend_schema(responses=AttemptSerializer)
    def get(self, request, pk):
        return Response(AttemptSerializer(get_object_or_404(owned(request.user), pk=pk)).data)


def result(attempt):
    if attempt.status != "submitted":
        raise Conflict("Submit the assessment before viewing its answers.")
    answers = {str(a.question_id): a for a in attempt.answers.select_related("question")}
    topics = {}
    reviews = []
    for public in attempt.question_order:
        answer = answers[public["id"]]
        topic = topics.setdefault(public["topic"], {"topic": public["topic"], "correct": 0, "total": 0})
        topic["correct"] += int(answer.is_correct)
        topic["total"] += 1
        reviews.append(
            {
                **public,
                "selected_option_key": answer.selected_option_key,
                "correct_option_key": answer.question.correct_option_key,
                "is_correct": answer.is_correct,
                "explanation": answer.question.explanation,
            }
        )
    evidence = attempt.skill_evidence.select_related("skill", "attempt__assessment").first()
    return AttemptResult(
        {
            "attempt_id": attempt.pk,
            "assessment_id": attempt.assessment_id,
            "title": attempt.assessment.title,
            "score": attempt.score,
            "correct_count": attempt.correct_count,
            "total_count": attempt.total_count,
            "passed": attempt.passed,
            "strength": attempt.strength,
            "profile_revision": attempt.profile_revision,
            "topic_results": list(topics.values()),
            "questions": reviews,
            "evidence": evidence,
        }
    ).data


class Result(APIView):
    @extend_schema(responses=AttemptResult)
    def get(self, request, pk):
        return Response(result(get_object_or_404(owned(request.user), pk=pk)))


def grade(attempt, selections):
    questions = {q["id"]: {o["key"] for o in q["options"]} for q in attempt.question_order}
    if selections.keys() != questions.keys() or any(key not in questions[qid] for qid, key in selections.items()):
        raise ValidationError({"answers": ["Provide one valid option for every question in this attempt."]})
    bank = {str(q.pk): q for q in attempt.assessment.questions.filter(pk__in=questions)}
    if bank.keys() != questions.keys():
        raise Conflict("The assessment version is unavailable.")
    answers = [
        AssessmentAnswer(
            attempt=attempt, question=bank[qid], selected_option_key=key, is_correct=key == bank[qid].correct_option_key
        )
        for qid, key in selections.items()
    ]
    attempt.correct_count = sum(a.is_correct for a in answers)
    attempt.score = (Decimal(100) * attempt.correct_count / attempt.total_count).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    attempt.passed = attempt.score >= attempt.assessment.pass_threshold
    attempt.status = "submitted"
    attempt.submitted_at = timezone.now()
    return answers


def record_submission(profile, attempt, selections):
    """Called with the profile and attempt locked, inside the caller's transaction."""
    if attempt.profile_id != profile.pk or attempt.status != "started" or attempt.expired:
        raise Conflict("This attempt is unavailable.")
    answers = grade(attempt, selections)
    if attempt.strength:
        profiles.advance(profile, confirmed=bool(profile.profile_confirmed_at))
    attempt.profile_revision = profile.revision
    attempt.save()
    AssessmentAnswer.objects.bulk_create(answers)
    if attempt.strength:
        CandidateSkill.objects.create(
            profile=profile,
            skill=attempt.assessment.skill,
            attempt=attempt,
            source_type="assessment",
            confirmation_state="assessed",
        )


class Submit(APIView):
    @extend_schema(request=Submission, responses=AttemptResult)
    @transaction.atomic
    def post(self, request, pk):
        profile = profiles.lock_profile(request.user)
        attempt = get_object_or_404(owned(request.user).select_for_update(), pk=pk, profile=profile)
        serializer = Submission(data=request.data)
        serializer.is_valid(raise_exception=True)
        selections = serializer.validated_data["answers"]
        if attempt.status == "submitted":
            previous = {str(a.question_id): a.selected_option_key for a in attempt.answers.all()}
            if selections != previous:
                raise Conflict("This attempt has already been submitted.")
            return Response(result(attempt))
        record_submission(profile, attempt, selections)
        return Response(result(attempt))
