from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CompanyViewSet, JobPostingViewSet

router = DefaultRouter()
router.register("companies", CompanyViewSet, basename="company")
router.register("jobs", JobPostingViewSet, basename="job")

urlpatterns = [
    path("", include(router.urls)),
]
