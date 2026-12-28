from django.contrib import admin
from .models import Company, JobPosting


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "is_racing", "priority", "ats_type", "last_scan_status", "last_scanned_at")
    list_filter = ("is_racing", "ats_type", "last_scan_status")
    search_fields = ("name", "website_url")


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ("company_name", "role", "status", "is_racing", "category", "is_intern_or_new_grad")
    list_filter = ("status", "is_racing", "category", "is_intern_or_new_grad")
    search_fields = ("company_name", "role")
