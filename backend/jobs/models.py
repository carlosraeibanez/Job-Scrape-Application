from django.db import models


class Company(models.Model):
    class ATSType(models.TextChoices):
        AUTO = "auto", "Auto-detect"
        GREENHOUSE = "greenhouse", "Greenhouse"
        LEVER = "lever", "Lever"
        ASHBY = "ashby", "Ashby"
        SMARTRECRUITERS = "smartrecruiters", "SmartRecruiters"
        CUSTOM = "custom", "Custom HTML"

    name = models.CharField(max_length=200, unique=True)
    website_url = models.URLField(max_length=500)
    careers_url = models.URLField(max_length=500, blank=True)
    ats_type = models.CharField(
        max_length=32,
        choices=ATSType.choices,
        default=ATSType.AUTO,
    )
    ats_identifier = models.CharField(max_length=200, blank=True)
    is_racing = models.BooleanField(default=False)
    priority = models.IntegerField(default=0)
    last_scanned_at = models.DateTimeField(null=True, blank=True)
    last_scan_status = models.CharField(max_length=64, blank=True)
    last_scan_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_racing", "-priority", "name"]
        verbose_name_plural = "companies"

    def __str__(self) -> str:
        return self.name


class JobPosting(models.Model):
    class Status(models.TextChoices):
        APPLY = "apply", "Apply"
        IN_PROGRESS = "in_progress", "In Progress"
        DONE = "done", "Done"

    class Category(models.TextChoices):
        SOFTWARE = "software", "Software Engineering"
        DATA = "data", "Data Science / Math"
        CYBER = "cyber", "Cybersecurity"
        IT = "it", "IT / Systems"
        OTHER = "other", "Other Tech"

    class Source(models.TextChoices):
        SCRAPER = "scraper", "Career Scraper"
        MANUAL = "manual", "Manual"

    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="jobs",
    )
    company_name = models.CharField(max_length=200)
    role = models.CharField(max_length=300)
    apply_url = models.URLField(max_length=800)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.APPLY,
        db_index=True,
    )
    location = models.CharField(max_length=200, blank=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.SOFTWARE,
    )
    is_racing = models.BooleanField(default=False, db_index=True)
    is_intern_or_new_grad = models.BooleanField(default=True)
    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.MANUAL,
    )
    notes = models.TextField(blank=True)
    posted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_racing", "-created_at", "company_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["company_name", "apply_url"],
                name="unique_company_apply_url",
            )
        ]

    def __str__(self) -> str:
        return f"{self.company_name} — {self.role} ({self.status})"
