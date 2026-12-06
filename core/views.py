from django.contrib.auth.decorators import login_required
from django.db.models import Count, F
from django.http import JsonResponse
from django.shortcuts import render

from .models import OperationalRecord


@login_required
def dashboard(request):
    # Beneficiaries per country.
    countries = (
        OperationalRecord.objects.values(name=F("country__name"))
        .annotate(beneficiaries=Count("beneficiary", distinct=True))
        .order_by("name")
    )
    # Beneficiaries per program within each country.
    programs = (
        OperationalRecord.objects.values(country_name=F("country__name"), program_name=F("program__name"))
        .annotate(beneficiaries=Count("beneficiary", distinct=True))
        .order_by("country_name", "program_name")
    )
    context = {"countries": countries, "programs": programs}
    return render(request, "core/dashboard.html", context)


def health(request):
    return JsonResponse({"status": "ok"})
