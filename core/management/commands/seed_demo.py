import random
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.models import (
    Beneficiary,
    Country,
    District,
    Membership,
    OperationalRecord,
    Program,
    RecordStatus,
    Role,
    User,
)

COUNTRIES = {"Westeros": 120, "Essos": 85, "Ulthos": 95}
PROGRAMS = ["Cash Transfer", "School Feeding"]
DISTRICTS_PER_COUNTRY = 3
USERS = [
    ("lep_admin", Role.LEP_ADMIN, None),
    ("westeros_admin", Role.COUNTRY_ADMIN, "Westeros"),
    ("westeros_officer", Role.COUNTRY_OFFICER, "Westeros"),
    ("essos_admin", Role.COUNTRY_ADMIN, "Essos"),
    ("ulthos_officer", Role.COUNTRY_OFFICER, "Ulthos"),
]


class Command(BaseCommand):
    help = "Create demo countries, beneficiaries, records and users."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is for local development only (DEBUG must be True).")

        random.seed(42)  # same data on every machine
        today = timezone.localdate()

        for name, total in COUNTRIES.items():
            country, _ = Country.objects.get_or_create(name=name)
            programs = [
                Program.objects.get_or_create(country=country, name=p)[0] for p in PROGRAMS
            ]
            districts = [
                District.objects.get_or_create(country=country, name=f"{name} District {i}")[0]
                for i in range(1, DISTRICTS_PER_COUNTRY + 1)
            ]
            for i in range(1, total + 1):
                beneficiary, _ = Beneficiary.objects.get_or_create(
                    country=country, reference=f"{i:04d}"
                )
                OperationalRecord.objects.get_or_create(
                    beneficiary=beneficiary,
                    program=random.choice(programs),
                    defaults={
                        "country": country,
                        "district": random.choice(districts),
                        "status": random.choice(RecordStatus.values),
                        "registration_date": today - timedelta(days=random.randint(0, 180)),
                    },
                )

        password = settings.DEMO_USER_PASSWORD
        new_users = []
        for username, role, country_name in USERS:
            user, created = User.objects.get_or_create(username=username)
            if created:
                user.set_password(password)
                user.save()
                new_users.append(username)
            country = Country.objects.get(name=country_name) if country_name else None
            Membership.objects.get_or_create(user=user, country=country, defaults={"role": role})

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        if new_users:
            self.stdout.write(f"Created users {', '.join(new_users)} with password: {password}")
        else:
            self.stdout.write("Demo users already exist; their passwords were not changed.")
