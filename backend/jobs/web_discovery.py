from __future__ import annotations

from datetime import datetime, timezone as dt_timezone

import httpx
from django.utils.dateparse import parse_datetime

from .models import JobPosting
from .scraper import USER_AGENT, classify_category, is_early_career, is_relevant_role

SIMPLIFY_INTERN_URL = (
    "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/dev/.github/scripts/listings.json"
)
SIMPLIFY_NEWGRAD_URL = (
    "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json"
)
REMOTIVE_SOFTWARE_URL = "https://remotive.com/api/remote-jobs?category=software-dev"

RACING_COMPANY_HINTS = (
    "racing",
    "motorsport",
    "formula",
    "nascar",
    "indycar",
    "penske",
    "andretti",
    "hendrick",
    "gibbs",
    "trackhouse",
    "mclaren",
    "haas",
    "red bull",
    "mercedes",
    "williams",
    "ferrari",
    "aston martin",
    "iracing",
    "pratt miller",
    "cosworth",
    "dallara",
    "multimatic",
    "porsche",
    "michelin",
    "goodyear",
    "pirelli",
    "brembo",
)


def is_racing_name(company_name: str) -> bool:
    lower = company_name.lower()
    return any(hint in lower for hint in RACING_COMPANY_HINTS)


def _clean_simplify_listings(
    items: list[dict],
    *,
    is_intern: bool,
) -> list[dict]:
    active_items = [
        item
        for item in items
        if item.get("active") is True
        and item.get("is_visible") is True
        and item.get("company_name")
        and item.get("title")
        and item.get("url")
        and is_relevant_role(str(item["title"]), include_non_intern_tech=True)
    ]
    # Prioritize racing/motorsport first, then most recently posted
    active_items.sort(
        key=lambda x: (
            1 if is_racing_name(str(x.get("company_name", ""))) else 0,
            int(x.get("date_posted") or 0),
        ),
        reverse=True,
    )
    results = []
    for item in active_items:
        locs = item.get("locations") or []
        loc_str = ", ".join(str(l) for l in locs[:2]) if isinstance(locs, list) else str(locs)
        title = str(item["title"]).strip()
        company_name = str(item["company_name"]).strip()
        posted_at = None
        if item.get("date_posted"):
            try:
                posted_at = datetime.fromtimestamp(int(item["date_posted"]), tz=dt_timezone.utc)
            except (TypeError, ValueError, OSError):
                posted_at = None
        results.append(
            {
                "company_name": company_name[:200],
                "role": title[:300],
                "apply_url": str(item["url"]).strip()[:800],
                "location": loc_str[:200],
                "category": classify_category(title),
                "is_racing": is_racing_name(company_name),
                "is_intern_or_new_grad": True if is_intern else is_early_career(title) or True,
                "posted_at": posted_at,
            }
        )
    return results


def _fetch_remotive(client: httpx.Client) -> list[dict]:
    resp = client.get(REMOTIVE_SOFTWARE_URL)
    resp.raise_for_status()
    jobs = resp.json().get("jobs", [])
    results = []
    for item in jobs:
        title = str(item.get("title") or "").strip()
        company_name = str(item.get("company_name") or "").strip()
        url = str(item.get("url") or "").strip()
        if not title or not company_name or not url:
            continue
        if not is_relevant_role(title, include_non_intern_tech=True):
            continue
        posted_at = None
        if item.get("publication_date"):
            posted_at = parse_datetime(str(item["publication_date"]))
        results.append(
            {
                "company_name": company_name[:200],
                "role": title[:300],
                "apply_url": url[:800],
                "location": str(item.get("candidate_required_location") or "")[:200],
                "category": classify_category(title),
                "is_racing": is_racing_name(company_name),
                "is_intern_or_new_grad": is_early_career(title),
                "posted_at": posted_at,
            }
        )
    return results


def discover_web_jobs(*, mode: str = "all", limit: int = 80) -> dict:
    """
    Scour public web job feeds (2027 internships, new-grad tech roles, and remote dev boards)
    and generate direct-to-application rows in the Apply sheet.
    """
    candidates: list[dict] = []
    sources_used: list[str] = []
    errors: list[str] = []

    with httpx.Client(
        timeout=20.0,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    ) as client:
        if mode in ("all", "internships"):
            try:
                r = client.get(SIMPLIFY_INTERN_URL)
                r.raise_for_status()
                candidates.extend(_clean_simplify_listings(r.json(), is_intern=True))
                sources_used.append("Summer2027-Internships")
            except Exception as exc:
                errors.append(f"Summer2027-Internships: {exc}")

        if mode in ("all", "new_grad"):
            try:
                r = client.get(SIMPLIFY_NEWGRAD_URL)
                r.raise_for_status()
                candidates.extend(_clean_simplify_listings(r.json(), is_intern=False))
                sources_used.append("New-Grad-Positions")
            except Exception as exc:
                errors.append(f"New-Grad-Positions: {exc}")

        if mode == "all":
            try:
                candidates.extend(_fetch_remotive(client))
                sources_used.append("Remotive")
            except Exception as exc:
                errors.append(f"Remotive: {exc}")

    # Re-sort combined list so racing companies always come first
    candidates.sort(key=lambda c: 1 if c["is_racing"] else 0, reverse=True)

    created = 0
    racing_created = 0
    checked = 0

    for item in candidates:
        if created >= limit:
            break
        checked += 1
        _, was_created = JobPosting.objects.get_or_create(
            company_name=item["company_name"],
            apply_url=item["apply_url"],
            defaults={
                "role": item["role"],
                "location": item["location"],
                "category": item["category"],
                "is_racing": item["is_racing"],
                "is_intern_or_new_grad": item["is_intern_or_new_grad"],
                "posted_at": item.get("posted_at"),
                "status": JobPosting.Status.APPLY,
                "source": JobPosting.Source.SCRAPER,
            },
        )
        if was_created:
            created += 1
            if item["is_racing"]:
                racing_created += 1

    return {
        "sources": sources_used,
        "matched": len(candidates),
        "checked": checked,
        "created": created,
        "racing_created": racing_created,
        "errors": errors,
    }
