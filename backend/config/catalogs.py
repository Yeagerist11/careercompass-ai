from rest_framework import generics, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination

from apps.jobs.models import JobRole
from apps.skills.models import Skill, SkillCategory
from apps.skills.serializers import SkillSerializer


class CatalogPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobRole
        fields = ("id", "slug", "title", "description")


class RoleCatalog(generics.ListAPIView):
    serializer_class = RoleSerializer
    pagination_class = CatalogPagination

    def get_queryset(self):
        q = self.request.query_params.get("q", "").strip()
        if len(q) > 100:
            raise ValidationError({"q": ["Search must be at most 100 characters."]})
        return JobRole.objects.filter(active=True, title__icontains=q)


class SkillCatalog(generics.ListAPIView):
    serializer_class = SkillSerializer
    pagination_class = CatalogPagination

    def get_queryset(self):
        q = self.request.query_params.get("q", "").strip()
        category = self.request.query_params.get("category")
        if len(q) > 100:
            raise ValidationError({"q": ["Search must be at most 100 characters."]})
        queryset = Skill.objects.filter(active=True, name__icontains=q)
        if category:
            if category not in SkillCategory.values:
                raise ValidationError({"category": ["Unknown skill category."]})
            queryset = queryset.filter(category=category)
        return queryset
