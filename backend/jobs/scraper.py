from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone as dt_timezone
from typing import Iterable
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from .models import Company, JobPosting

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

TECH_KEYWORDS = (
    "software",
    "swe",
    "developer",
    "engineer",
    "data",
    "analytics",
    "analyst",
    "machine learning",
    "ml ",
    "ai ",
    "cyber",
    "security",
    "infosec",
    "it ",
    "information technology",
    "systems",
    "infrastructure",
    "cloud",
    "devops",
    "simulation",
    "telemetry",
    "embedded",
    "controls",
    "python",
    "typescript",
    "c++",
    "math",
    "quant",
    "backend",
    "frontend",
    "full stack",
    "fullstack",
    "platform",
    "network",
)

EARLY_CAREER_KEYWORDS = (
    "intern",
    "internship",
    "co-op",
    "coop",
    "student",
    "university",
    "campus",
    "early career",
    "entry",
    "junior",
    "associate",
    "new grad",
    "graduate",
    "2026",
    "2027",
)

CAREERS_LINK_HINTS = (
    "career",
    "careers",
    "jobs",
    "join-us",
    "join-our-team",
    "opportunities",
    "work-with-us",
    "openings",
)

ATS_PATTERNS = {
    "greenhouse": re.compile(r"(?:boards\.greenhouse\.io|job-boards\.greenhouse\.io)/([a-zA-Z0-9_-]+)"),
    "lever": re.compile(r"jobs\.lever\.co/([a-zA-Z0-9_-]+)"),
    "ashby": re.compile(r"jobs\.ashbyhq\.com/([a-zA-Z0-9_.-]+)"),
    "smartrecruiters": re.compile(r"jobs\.smartrecruiters\.com/([a-zA-Z0-9_-]+)"),
}


@dataclass
class ScrapedJob:
    role: str
    apply_url: str
    location: str = ""
    category: str = JobPosting.Category.SOFTWARE
    is_intern_or_new_grad: bool = False
    posted_at: datetime | None = None


def _parse_iso_datetime(value: object) -> datetime | None:
    if not value:
        return None
    raw = str(value).strip()
    dt = parse_datetime(raw)
    if dt is not None:
        if timezone.is_naive(dt):
            return dt.replace(tzinfo=dt_timezone.utc)
        return dt
    d = parse_date(raw)
    if d is not None:
        return datetime(d.year, d.month, d.day, tzinfo=dt_timezone.utc)
    return None


def classify_category(title: str) -> str:
    lower = title.lower()
    if any(k in lower for k in ("cyber", "security", "infosec", "soc ", "penetration")):
        return JobPosting.Category.CYBER
    if any(k in lower for k in ("data", "analytics", "analyst", "machine learning", "ml ", "ai ", "math", "quant")):
        return JobPosting.Category.DATA
    if any(k in lower for k in ("it ", "information technology", "helpdesk", "support", "network", "sysadmin")):
        return JobPosting.Category.IT
    if any(k in lower for k in ("software", "swe", "developer", "backend", "frontend", "full stack", "fullstack", "embedded", "simulation", "telemetry", "controls", "platform", "cloud", "devops", "systems")):
        return JobPosting.Category.SOFTWARE
    return JobPosting.Category.OTHER


def is_early_career(title: str) -> bool:
    lower = title.lower()
    return any(k in lower for k in EARLY_CAREER_KEYWORDS)


def is_relevant_role(title: str, *, include_non_intern_tech: bool = True) -> bool:
    lower = f" {title.lower()} "
    has_tech = any(k in lower for k in TECH_KEYWORDS)
    has_early = is_early_career(title)
    if has_tech and has_early:
        return True
    if include_non_intern_tech and has_tech:
        return True
    return False


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=15.0,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json"},
    )


def _fetch_greenhouse(client: httpx.Client, identifier: str) -> list[ScrapedJob]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{identifier}/jobs"
    resp = client.get(url)
    resp.raise_for_status()
    data = resp.json()
    results: list[ScrapedJob] = []
    for item in data.get("jobs", []):
        title = (item.get("title") or "").strip()
        apply_url = (item.get("absolute_url") or "").strip()
        if not title or not apply_url:
            continue
        loc = ""
        if isinstance(item.get("location"), dict):
            loc = (item["location"].get("name") or "").strip()
        results.append(
            ScrapedJob(
                role=title,
                apply_url=apply_url,
                location=loc,
                category=classify_category(title),
                is_intern_or_new_grad=is_early_career(title),
                posted_at=_parse_iso_datetime(item.get("first_published") or item.get("updated_at")),
            )
        )
    return results


def _fetch_lever(client: httpx.Client, identifier: str) -> list[ScrapedJob]:
    url = f"https://api.lever.co/v0/postings/{identifier}?mode=json"
    resp = client.get(url)
    resp.raise_for_status()
    data = resp.json()
    results: list[ScrapedJob] = []
    for item in data:
        title = (item.get("text") or "").strip()
        apply_url = (item.get("applyUrl") or item.get("hostedUrl") or "").strip()
        if not title or not apply_url:
            continue
        loc = ""
        if isinstance(item.get("categories"), dict):
            loc = (item["categories"].get("location") or "").strip()
        posted_at = None
        if item.get("createdAt"):
            try:
                posted_at = datetime.fromtimestamp(int(item["createdAt"]) / 1000, tz=dt_timezone.utc)
            except (TypeError, ValueError, OSError):
                posted_at = None
        results.append(
            ScrapedJob(
                role=title,
                apply_url=apply_url,
                location=loc,
                category=classify_category(title),
                is_intern_or_new_grad=is_early_career(title),
                posted_at=posted_at,
            )
        )
    return results


def _fetch_ashby(client: httpx.Client, identifier: str) -> list[ScrapedJob]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{identifier}"
    resp = client.get(url)
    resp.raise_for_status()
    data = resp.json()
    results: list[ScrapedJob] = []
    for item in data.get("jobs", []):
        title = (item.get("title") or "").strip()
        apply_url = (item.get("applyUrl") or item.get("jobUrl") or "").strip()
        if not title or not apply_url:
            continue
        loc = (item.get("location") or "").strip()
        results.append(
            ScrapedJob(
                role=title,
                apply_url=apply_url,
                location=loc,
                category=classify_category(title),
                is_intern_or_new_grad=is_early_career(title),
                posted_at=_parse_iso_datetime(item.get("publishedAt")),
            )
        )
    return results


def _fetch_smartrecruiters(client: httpx.Client, identifier: str) -> list[ScrapedJob]:
    url = f"https://api.smartrecruiters.com/v1/companies/{identifier}/postings"
    resp = client.get(url)
    resp.raise_for_status()
    data = resp.json()
    results: list[ScrapedJob] = []
    for item in data.get("content", []):
        title = (item.get("name") or "").strip()
        posting_id = item.get("id")
        apply_url = (
            f"https://jobs.smartrecruiters.com/{identifier}/{posting_id}"
            if posting_id
            else ""
        )
        if not title or not apply_url:
            continue
        loc_obj = item.get("location") or {}
        loc = ", ".join(filter(None, [loc_obj.get("city"), loc_obj.get("region"), loc_obj.get("country")]))
        results.append(
            ScrapedJob(
                role=title,
                apply_url=apply_url,
                location=loc,
                category=classify_category(title),
                is_intern_or_new_grad=is_early_career(title),
                posted_at=_parse_iso_datetime(item.get("releasedDate")),
            )
        )
    return results


def _detect_ats_in_html(html: str) -> tuple[str, str] | None:
    for ats_name, pattern in ATS_PATTERNS.items():
        match = pattern.search(html)
        if match:
            return ats_name, match.group(1)
    return None


def _discover_careers_url(client: httpx.Client, website_url: str) -> str:
    resp = client.get(website_url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        text = anchor.get_text(" ", strip=True).lower()
        combined = f"{href.lower()} {text}"
        if any(hint in combined for hint in CAREERS_LINK_HINTS):
            return urljoin(website_url, href)
    return website_url


def _extract_jobs_from_html(html: str, base_url: str) -> list[ScrapedJob]:
    soup = BeautifulSoup(html, "html.parser")
    results: list[ScrapedJob] = []
    seen_urls: set[str] = set()

    # 1. Check JSON-LD JobPosting schema if present
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string or ""
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        items = payload if isinstance(payload, list) else [payload]
        for obj in items:
            if not isinstance(obj, dict) or obj.get("@type") != "JobPosting":
                continue
            title = (obj.get("title") or "").strip()
            apply_url = (obj.get("url") or base_url).strip()
            if title and apply_url not in seen_urls:
                seen_urls.add(apply_url)
                results.append(
                    ScrapedJob(
                        role=title,
                        apply_url=urljoin(base_url, apply_url),
                        category=classify_category(title),
                        is_intern_or_new_grad=is_early_career(title),
                        posted_at=_parse_iso_datetime(obj.get("datePosted")),
                    )
                )

    # 2. Scan anchor tags that look like job postings or apply links
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
            continue
        text = " ".join(anchor.get_text(" ", strip=True).split())
        if len(text) < 4 or len(text) > 140:
            continue
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        if parsed.scheme not in ("http", "https"):
            continue
        if full_url in seen_urls:
            continue
        if is_relevant_role(text, include_non_intern_tech=True):
            seen_urls.add(full_url)
            results.append(
                ScrapedJob(
                    role=text,
                    apply_url=full_url,
                    category=classify_category(text),
                    is_intern_or_new_grad=is_early_career(text),
                )
            )

    return results


def scrape_company(
    company: Company,
    *,
    only_intern_or_new_grad: bool = False,
) -> dict:
    """Scour a single company's career page/ATS and save matching JobPosting rows."""
    created_count = 0
    matched_count = 0

    with _client() as client:
        try:
            raw_jobs: list[ScrapedJob] = []
            ats_type = company.ats_type
            ats_id = company.ats_identifier.strip()

            if ats_type == Company.ATSType.GREENHOUSE and ats_id:
                raw_jobs = _fetch_greenhouse(client, ats_id)
            elif ats_type == Company.ATSType.LEVER and ats_id:
                raw_jobs = _fetch_lever(client, ats_id)
            elif ats_type == Company.ATSType.ASHBY and ats_id:
                raw_jobs = _fetch_ashby(client, ats_id)
            elif ats_type == Company.ATSType.SMARTRECRUITERS and ats_id:
                raw_jobs = _fetch_smartrecruiters(client, ats_id)
            else:
                target_url = company.careers_url or _discover_careers_url(client, company.website_url)
                if not company.careers_url and target_url != company.website_url:
                    company.careers_url = target_url

                resp = client.get(target_url)
                if resp.status_code == 404 and target_url != company.website_url:
                    discovered = _discover_careers_url(client, company.website_url)
                    if discovered != target_url:
                        target_url = discovered
                        company.careers_url = discovered
                        resp = client.get(target_url)
                resp.raise_for_status()
                html = resp.text

                detected = _detect_ats_in_html(html)
                if detected:
                    det_type, det_id = detected
                    company.ats_type = det_type
                    company.ats_identifier = det_id
                    if det_type == "greenhouse":
                        raw_jobs = _fetch_greenhouse(client, det_id)
                    elif det_type == "lever":
                        raw_jobs = _fetch_lever(client, det_id)
                    elif det_type == "ashby":
                        raw_jobs = _fetch_ashby(client, det_id)
                    elif det_type == "smartrecruiters":
                        raw_jobs = _fetch_smartrecruiters(client, det_id)
                else:
                    raw_jobs = _extract_jobs_from_html(html, target_url)

            filtered = [
                job
                for job in raw_jobs
                if is_relevant_role(
                    job.role,
                    include_non_intern_tech=not only_intern_or_new_grad,
                )
            ]
            matched_count = len(filtered)

            for job in filtered:
                _, created = JobPosting.objects.get_or_create(
                    company_name=company.name,
                    apply_url=job.apply_url,
                    defaults={
                        "company": company,
                        "role": job.role[:300],
                        "location": job.location[:200],
                        "category": job.category,
                        "is_racing": company.is_racing,
                        "is_intern_or_new_grad": job.is_intern_or_new_grad,
                        "posted_at": job.posted_at,
                        "status": JobPosting.Status.APPLY,
                        "source": JobPosting.Source.SCRAPER,
                    },
                )
                if created:
                    created_count += 1

            company.last_scanned_at = timezone.now()
            company.last_scan_status = "ok" if matched_count > 0 else "no_matches"
            company.last_scan_error = ""
            company.save()
        except Exception as exc:
            company.last_scanned_at = timezone.now()
            company.last_scan_status = "error"
            company.last_scan_error = str(exc)[:500]
            company.save()

    return {
        "company": company.name,
        "status": company.last_scan_status,
        "matched": matched_count,
        "created": created_count,
        "error": company.last_scan_error,
    }


def scrape_companies(
    companies: Iterable[Company],
    *,
    only_intern_or_new_grad: bool = False,
) -> list[dict]:
    return [
        scrape_company(c, only_intern_or_new_grad=only_intern_or_new_grad)
        for c in companies
    ]
