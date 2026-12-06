from django.db.models import Count, Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.access import admin_countries, is_lep_admin, visible_countries
from core.models import Membership, OperationalRecord, User
from core.stats import beneficiaries_by_country, beneficiaries_by_program

from .permissions import CanListUsers, IsLepAdmin
from .serializers import CountryDetailSerializer, CountrySerializer, UserSerializer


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


class UserListView(generics.ListAPIView):
    """LEP admins see all users, country admins see users of the countries they administer,
    with only the memberships in those countries."""

    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, CanListUsers]

    def get_queryset(self):
        user = self.request.user
        if is_lep_admin(user):
            users = User.objects.all()
            memberships = Membership.objects.all()
        else:
            countries = admin_countries(user)
            users = User.objects.filter(memberships__country__in=countries).distinct()
            memberships = Membership.objects.filter(country__in=countries)
        return users.order_by("username").prefetch_related(
            Prefetch(
                "memberships",
                queryset=memberships.select_related("country"),
                to_attr="visible_memberships",
            )
        )
