from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from .access import is_lep_admin, visible_countries
from .models import OperationalRecord
from .stats import beneficiaries_by_country, beneficiaries_by_program


@login_required
def dashboard(request):
    countries_in_scope = visible_countries(request.user)
    records = OperationalRecord.objects.filter(country__in=countries_in_scope)
    context = {
        "is_lep_admin": is_lep_admin(request.user),
        "has_access": countries_in_scope.exists(),
        "countries": beneficiaries_by_country(records),
        "programs": beneficiaries_by_program(records),
    }
    return render(request, "core/dashboard.html", context)


def health(request):
    return JsonResponse({"status": "ok"})
