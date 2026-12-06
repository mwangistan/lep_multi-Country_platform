from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.access import visible_countries
from core.models import OperationalRecord
from core.stats import beneficiaries_by_country, beneficiaries_by_program

from .permissions import IsLepAdmin
from .serializers import CountryDetailSerializer, CountrySerializer


class CountryListView(generics.ListAPIView):
    """Countries the authenticated user is allowed to see."""

    serializer_class = CountrySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return visible_countries(self.request.user).order_by("name")


class CountryDetailView(generics.RetrieveAPIView):
    """One country. Countries outside the user's scope return 404"""

    serializer_class = CountryDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return visible_countries(self.request.user).prefetch_related("programs", "districts")


class CountryDashboardView(APIView):
    """Operational statistics for one country in the user's scope."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        country = get_object_or_404(visible_countries(request.user), pk=pk)
        records = OperationalRecord.objects.filter(country=country)
        return Response(
            {
                "country": {"id": country.id, "name": country.name},
                "beneficiaries": records.values("beneficiary").distinct().count(),
                "records": records.count(),
                "by_status": {
                    row["status"]: row["n"]
                    for row in records.values("status").annotate(n=Count("id")).order_by("status")
                },
                "by_program": [
                    {"program": row["program_name"], "beneficiaries": row["beneficiaries"]}
                    for row in beneficiaries_by_program(records)
                ],
            }
        )


class DashboardView(APIView):
    """Consolidated statistics across all countries, for LEP administrators."""

    permission_classes = [IsAuthenticated, IsLepAdmin]

    def get(self, request):
        records = OperationalRecord.objects.all()
        countries = list(beneficiaries_by_country(records))
        return Response(
            {
                "totals": {
                    "countries": len(countries),
                    "beneficiaries": sum(c["beneficiaries"] for c in countries),
                    "records": records.count(),
                },
                "countries": countries,
                "by_program": list(beneficiaries_by_program(records)),
            }
        )
