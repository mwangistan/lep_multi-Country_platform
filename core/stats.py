"""Dashboard figures, shared by the web dashboard and the API.

Each function takes an already access-filtered OperationalRecord queryset.
"""
from django.db.models import Count, F


def beneficiaries_by_country(records):
    return (
        records.values(name=F("country__name"))
        .annotate(beneficiaries=Count("beneficiary", distinct=True))
        .order_by("name")
    )


def beneficiaries_by_program(records):
    return (
        records.values(country_name=F("country__name"), program_name=F("program__name"))
        .annotate(beneficiaries=Count("beneficiary", distinct=True))
        .order_by("country_name", "program_name")
    )
