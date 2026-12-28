from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.skills.models import CandidateSkill
from apps.skills.serializers import AddSkillSerializer, EditSkillSerializer, EvidenceSummarySerializer
from config.api import Conflict

from . import services
from .models import CandidateProfile, Certification, Education, Project, WorkExperience
from .serializers import (
    CertificationSerializer,
    ConfirmProfileSerializer,
    EducationSerializer,
    ExperienceSerializer,
    ProfileSerializer,
    ProjectSerializer,
)

REVISION_HEADER = OpenApiParameter(
    "If-Match",
    str,
    OpenApiParameter.HEADER,
    required=True,
    description='Current profile ETag, for example "profile:1".',
)


def profile_response(profile, *, status=200):
    refreshed = services.aggregate_profiles().get(pk=profile.pk)
    return Response(
        ProfileSerializer(refreshed).data, status=status, headers={"ETag": services.revision_tag(refreshed)}
    )


class ProfileView(APIView):
    @extend_schema(responses=ProfileSerializer)
    @transaction.atomic
    def get(self, request):
        return profile_response(services.lock_profile(request.user))

    @extend_schema(
        request=ProfileSerializer,
        responses={201: ProfileSerializer},
        examples=[
            OpenApiExample(
                "Synthetic profile",
                value={
                    "headline": "Data science student",
                    "summary": "Learning statistical analysis",
                    "employment_preference": "remote",
                    "available_hours_per_week": 5,
                },
                request_only=True,
            )
        ],
    )
    @transaction.atomic
    def post(self, request):
        services.lock_user(request.user)
        if CandidateProfile.objects.filter(user=request.user).exists():
            raise Conflict("You already have a profile.")
        serializer = ProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return profile_response(serializer.save(user=request.user), status=201)

    @extend_schema(request=ProfileSerializer, responses=ProfileSerializer, parameters=[REVISION_HEADER])
    @transaction.atomic
    def patch(self, request):
        profile = services.lock_profile(request.user)
        services.check_revision(request, profile)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        summary_changed = (
            "summary" in serializer.validated_data and serializer.validated_data["summary"] != profile.summary
        )
        serializer.save(**({"summary_source": None} if summary_changed else {}))
        services.advance(profile)
        return profile_response(profile)


class ConfirmProfileView(APIView):
    @extend_schema(request=ConfirmProfileSerializer, responses=ProfileSerializer, parameters=[REVISION_HEADER])
    @transaction.atomic
    def post(self, request):
        profile = services.lock_profile(request.user)
        services.check_revision(request, profile)
        serializer = ConfirmProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not (profile.skill_evidence.exists() or profile.experience.exists() or profile.projects.exists()):
            raise ValidationError(
                {"profile": ["Record a skill, experience or project before confirming your profile."]}
            )
        profile.experience_known = serializer.validated_data["experience_known"]
        profile.save(update_fields=["experience_known", "updated_at"])
        services.advance(profile, confirmed=True)
        return profile_response(profile)


class OwnedResourceMixin:
    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.model.objects.none()
        return self.model.objects.filter(profile__user=self.request.user)

    def mutate_response(self, profile, instance=None, http_status=200):
        services.advance(profile)
        data = self.get_serializer(instance).data if instance is not None else None
        return Response(data, status=http_status, headers={"ETag": services.revision_tag(profile)})


class OwnedListCreate(OwnedResourceMixin, generics.ListCreateAPIView):
    def list(self, request, *args, **kwargs):
        get_object_or_404(CandidateProfile, user=request.user)
        return super().list(request, *args, **kwargs)

    @extend_schema(parameters=[REVISION_HEADER])
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        profile = services.lock_profile(request.user)
        services.check_revision(request, profile)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.mutate_response(profile, serializer.save(profile=profile), 201)


class OwnedDetail(OwnedResourceMixin, generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]

    @extend_schema(parameters=[REVISION_HEADER])
    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        profile = services.lock_profile(request.user)
        instance = self.get_object()
        services.check_revision(request, profile)
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return self.mutate_response(profile, serializer.save())

    @extend_schema(parameters=[REVISION_HEADER])
    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        profile = services.lock_profile(request.user)
        instance = self.get_object()
        services.check_revision(request, profile)
        instance.delete()
        return self.mutate_response(profile, http_status=204)


class EducationList(OwnedListCreate):
    model, serializer_class = Education, EducationSerializer


class EducationDetail(OwnedDetail):
    model, serializer_class = Education, EducationSerializer


class ExperienceList(OwnedListCreate):
    model, serializer_class = WorkExperience, ExperienceSerializer


class ExperienceDetail(OwnedDetail):
    model, serializer_class = WorkExperience, ExperienceSerializer


class ProjectList(OwnedListCreate):
    model, serializer_class = Project, ProjectSerializer


class ProjectDetail(OwnedDetail):
    model, serializer_class = Project, ProjectSerializer


class CertificationList(OwnedListCreate):
    model, serializer_class = Certification, CertificationSerializer


class CertificationDetail(OwnedDetail):
    model, serializer_class = Certification, CertificationSerializer


class SkillList(OwnedListCreate):
    model, serializer_class = CandidateSkill, EvidenceSummarySerializer

    def get_queryset(self):
        return super().get_queryset().select_related("skill", "attempt__assessment")

    def list(self, request, *args, **kwargs):
        get_object_or_404(CandidateProfile, user=request.user)
        groups = {}
        for evidence in self.get_queryset():
            groups.setdefault(evidence.skill_id, []).append(evidence)
        page = self.paginate_queryset(list(groups.values()))
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @extend_schema(request=AddSkillSerializer, responses={201: EvidenceSummarySerializer}, parameters=[REVISION_HEADER])
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        profile = services.lock_profile(request.user)
        services.check_revision(request, profile)
        serializer = AddSkillSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if CandidateSkill.objects.filter(
            profile=profile, skill=serializer.validated_data["skill"], source_type="manual"
        ).exists():
            raise Conflict("You already reported this skill.")
        instance = CandidateSkill.objects.create(profile=profile, **serializer.validated_data)
        return self.mutate_response(profile, instance, 201)


class SkillDetail(OwnedDetail):
    model, serializer_class = CandidateSkill, EvidenceSummarySerializer

    def get_queryset(self):
        return super().get_queryset().filter(source_type="manual").select_related("skill")

    @extend_schema(request=EditSkillSerializer, responses=EvidenceSummarySerializer, parameters=[REVISION_HEADER])
    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        profile = services.lock_profile(request.user)
        instance = self.get_object()
        services.check_revision(request, profile)
        serializer = EditSkillSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return self.mutate_response(profile, instance)
