from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from core.access import visible_countries

from .serializers import CountrySerializer


class CountryListView(generics.ListAPIView):
    """Countries the authenticated user is allowed to see."""

    serializer_class = CountrySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return visible_countries(self.request.user).order_by("name")
