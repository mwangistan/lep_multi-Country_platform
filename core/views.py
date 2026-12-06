from django.contrib.auth.decorators import login_required
from django.db.models import Count, F
from django.http import JsonResponse
from django.shortcuts import render

from .access import is_lep_admin, visible_countries
from .models import OperationalRecord


@login_required
def dashboard(request):
    countries_in_scope = visible_countries(request.user)
    records = OperationalRecord.objects.filter(country__in=countries_in_scope)
    # Beneficiaries per country.
    countries = (
        records.values(name=F("country__name"))
        .annotate(beneficiaries=Count("beneficiary", distinct=True))
        .order_by("name")
    )
    # Beneficiaries per program within each country.
    programs = (
        records.values(country_name=F("country__name"), program_name=F("program__name"))
        .annotate(beneficiaries=Count("beneficiary", distinct=True))
        .order_by("country_name", "program_name")
    )
    context = {
        "is_lep_admin": is_lep_admin(request.user),
        "has_access": countries_in_scope.exists(),
        "countries": countries,
        "programs": programs,
    }
    return render(request, "core/dashboard.html", context)


def health(request):
    return JsonResponse({"status": "ok"})
