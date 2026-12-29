from django.db.models import Count, Q
from django.db.models.functions import Coalesce
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Company, JobPosting
from .scraper import scrape_companies, scrape_company
from .seed_data import ensure_seed_companies
from .serializers import CompanySerializer, JobPostingSerializer
from .web_discovery import discover_web_jobs


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer

    @action(detail=False, methods=["post"])
    def seed(self, request):
        created = ensure_seed_companies()
        return Response({"seeded": created, "total": Company.objects.count()})

    @action(detail=True, methods=["post"])
    def scan(self, request, pk=None):
        company = self.get_object()
        only_early = bool(request.data.get("only_intern_or_new_grad", False))
        result = scrape_company(company, only_intern_or_new_grad=only_early)
        return Response(result)

    @action(detail=False, methods=["post"])
    def scan_all(self, request):
        ensure_seed_companies()
        racing_only = bool(request.data.get("racing_only", False))
        only_early = bool(request.data.get("only_intern_or_new_grad", False))
        qs = Company.objects.all()
        if racing_only:
            qs = qs.filter(is_racing=True)
        results = scrape_companies(qs, only_intern_or_new_grad=only_early)
        return Response({"results": results})


class JobPostingViewSet(viewsets.ModelViewSet):
    serializer_class = JobPostingSerializer

    def get_queryset(self):
        qs = JobPosting.objects.select_related("company").all()
        status_param = self.request.query_params.get("status")
        if status_param in (
            JobPosting.Status.APPLY,
            JobPosting.Status.IN_PROGRESS,
            JobPosting.Status.DONE,
        ):
            qs = qs.filter(status=status_param)

        racing_only = self.request.query_params.get("racing_only")
        if racing_only == "true":
            qs = qs.filter(is_racing=True)

        early_only = self.request.query_params.get("early_only")
        if early_only == "true":
            qs = qs.filter(is_intern_or_new_grad=True)

        category = self.request.query_params.get("category")
        if category:
            qs = qs.filter(category=category)

        search = self.request.query_params.get("q")
        if search:
            qs = qs.filter(
                Q(company_name__icontains=search)
                | Q(role__icontains=search)
                | Q(location__icontains=search)
            )

        cities_param = self.request.query_params.get("cities", "")
        city_terms = [c.strip() for c in cities_param.split(",") if c.strip()]
        if city_terms:
            city_query = Q()
            for term in city_terms:
                city_query |= Q(location__icontains=term)
            qs = qs.filter(city_query)

        sort = self.request.query_params.get("sort", "newest")
        qs = qs.annotate(effective_date=Coalesce("posted_at", "created_at"))
        if sort == "oldest":
            return qs.order_by("effective_date", "-is_racing", "company_name")
        return qs.order_by("-effective_date", "-is_racing", "company_name")

    @action(detail=False, methods=["get"])
    def summary(self, request):
        counts = JobPosting.objects.values("status").annotate(total=Count("id"))
        by_status = {
            JobPosting.Status.APPLY: 0,
            JobPosting.Status.IN_PROGRESS: 0,
            JobPosting.Status.DONE: 0,
        }
        for row in counts:
            by_status[row["status"]] = row["total"]
        return Response(
            {
                "counts": by_status,
                "companies": Company.objects.count(),
                "racing_companies": Company.objects.filter(is_racing=True).count(),
            }
        )

    @action(detail=False, methods=["post"])
    def discover_web(self, request):
        mode = str(request.data.get("mode", "all"))
        if mode not in ("all", "internships", "new_grad"):
            mode = "all"
        try:
            limit = min(max(int(request.data.get("limit", 80)), 1), 250)
        except (TypeError, ValueError):
            limit = 80
        result = discover_web_jobs(mode=mode, limit=limit)
        return Response(result)
