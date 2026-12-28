from .models import Company

SEED_COMPANIES = [
    # --- Prioritized Racing & Motorsport Companies ---
    {
        "name": "Andretti Global",
        "website_url": "https://www.andrettiglobal.com",
        "careers_url": "https://www.andrettiglobal.com/careers/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 100,
    },
    {
        "name": "Team Penske",
        "website_url": "https://www.teampenske.com",
        "careers_url": "https://www.teampenske.com/careers/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 100,
    },
    {
        "name": "Hendrick Motorsports",
        "website_url": "https://www.hendrickmotorsports.com",
        "careers_url": "https://www.hendrickmotorsports.com/careers",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 100,
    },
    {
        "name": "Joe Gibbs Racing",
        "website_url": "https://www.joegibbsracing.com",
        "careers_url": "https://www.joegibbsracing.com/careers",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 95,
    },
    {
        "name": "Trackhouse Racing",
        "website_url": "https://www.trackhouse.com",
        "careers_url": "https://www.trackhouse.com/careers",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 95,
    },
    {
        "name": "McLaren Racing",
        "website_url": "https://www.mclaren.com/racing/",
        "careers_url": "https://racingcareers.mclaren.com/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 95,
    },
    {
        "name": "MoneyGram Haas F1 Team",
        "website_url": "https://www.haasf1team.com",
        "careers_url": "https://www.haasf1team.com/careers",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 95,
    },
    {
        "name": "Oracle Red Bull Racing",
        "website_url": "https://www.redbullracing.com",
        "careers_url": "https://www.redbullracing.com/int-en/careers",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 90,
    },
    {
        "name": "Mercedes-AMG Petronas F1",
        "website_url": "https://www.mercedesamgf1.com",
        "careers_url": "https://www.mercedesamgf1.com/careers",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 90,
    },
    {
        "name": "Williams Racing",
        "website_url": "https://www.williamsf1.com",
        "careers_url": "https://www.williamsf1.com/careers",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 90,
    },
    {
        "name": "iRacing",
        "website_url": "https://www.iracing.com",
        "careers_url": "https://www.iracing.com/careers/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 90,
    },
    {
        "name": "Pratt Miller",
        "website_url": "https://www.prattmiller.com",
        "careers_url": "https://www.prattmiller.com/careers/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 85,
    },
    {
        "name": "Cosworth",
        "website_url": "https://www.cosworth.com",
        "careers_url": "https://www.cosworth.com/careers/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 85,
    },
    {
        "name": "NASCAR",
        "website_url": "https://www.nascar.com",
        "careers_url": "https://www.nascar.com/careers/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 85,
    },
    {
        "name": "Formula 1",
        "website_url": "https://corp.formula1.com",
        "careers_url": "https://corp.formula1.com/careers/",
        "ats_type": Company.ATSType.AUTO,
        "is_racing": True,
        "priority": 85,
    },
    # --- High-Reliability Tech / Cyber / Data Companies (Public ATS Boards) ---
    {
        "name": "Cloudflare",
        "website_url": "https://www.cloudflare.com",
        "careers_url": "https://www.cloudflare.com/careers/jobs/",
        "ats_type": Company.ATSType.GREENHOUSE,
        "ats_identifier": "cloudflare",
        "is_racing": False,
        "priority": 50,
    },
    {
        "name": "Databricks",
        "website_url": "https://www.databricks.com",
        "careers_url": "https://www.databricks.com/company/careers",
        "ats_type": Company.ATSType.GREENHOUSE,
        "ats_identifier": "databricks",
        "is_racing": False,
        "priority": 50,
    },
    {
        "name": "Stripe",
        "website_url": "https://stripe.com",
        "careers_url": "https://stripe.com/jobs",
        "ats_type": Company.ATSType.GREENHOUSE,
        "ats_identifier": "stripe",
        "is_racing": False,
        "priority": 50,
    },
]


def ensure_seed_companies() -> int:
    created = 0
    for item in SEED_COMPANIES:
        _, was_created = Company.objects.get_or_create(
            name=item["name"],
            defaults=item,
        )
        if was_created:
            created += 1
    return created
