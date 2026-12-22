from django.urls import path

from . import views

urlpatterns = [
    path("", views.ProfileView.as_view(), name="profile"),
    path("confirm/", views.ConfirmProfileView.as_view(), name="profile-confirm"),
    path("education/", views.EducationList.as_view(), name="education-list"),
    path("education/<uuid:pk>/", views.EducationDetail.as_view(), name="education-detail"),
    path("experience/", views.ExperienceList.as_view(), name="experience-list"),
    path("experience/<uuid:pk>/", views.ExperienceDetail.as_view(), name="experience-detail"),
    path("projects/", views.ProjectList.as_view(), name="project-list"),
    path("projects/<uuid:pk>/", views.ProjectDetail.as_view(), name="project-detail"),
    path("certifications/", views.CertificationList.as_view(), name="certification-list"),
    path("certifications/<uuid:pk>/", views.CertificationDetail.as_view(), name="certification-detail"),
    path("skills/", views.SkillList.as_view(), name="profile-skill-list"),
    path("skills/<uuid:pk>/", views.SkillDetail.as_view(), name="profile-skill-detail"),
]
