from django.core.management.base import BaseCommand
from jobs.models import Company
from jobs.scraper import scrape_companies
from jobs.seed_data import ensure_seed_companies


class Command(BaseCommand):
    help = "Seed target racing and tech companies and optionally scan their career pages."

    def add_arguments(self, parser):
        parser.add_argument("--scan", action="store_true", help="Scan all seeded companies after seeding.")
        parser.add_argument("--racing-only", action="store_true", help="Only scan racing companies.")

    def handle(self, *args, **options):
        created = ensure_seed_companies()
        self.stdout.write(self.style.SUCCESS(f"Seeded {created} new companies (total: {Company.objects.count()})."))
        if options["scan"]:
            qs = Company.objects.filter(is_racing=True) if options["racing_only"] else Company.objects.all()
            results = scrape_companies(qs)
            for res in results:
                self.stdout.write(
                    f" - {res['company']}: {res['status']} (matched={res['matched']}, created={res['created']})"
                )
