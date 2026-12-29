from rest_framework import serializers
from .models import Company, JobPosting


class CompanySerializer(serializers.ModelSerializer):
    job_count = serializers.IntegerField(source="jobs.count", read_only=True)

    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "website_url",
            "careers_url",
            "ats_type",
            "ats_identifier",
            "is_racing",
            "priority",
            "last_scanned_at",
            "last_scan_status",
            "last_scan_error",
            "job_count",
            "created_at",
        ]
        read_only_fields = ["last_scanned_at", "last_scan_status", "last_scan_error", "created_at"]


class JobPostingSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobPosting
        fields = [
            "id",
            "company",
            "company_name",
            "role",
            "apply_url",
            "status",
            "location",
            "category",
            "is_racing",
            "is_intern_or_new_grad",
            "source",
            "notes",
            "posted_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]
