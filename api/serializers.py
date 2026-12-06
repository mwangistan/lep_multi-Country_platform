from rest_framework import serializers

from core.models import Country, Membership, User


class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ["id", "name", "is_active"]


class NamedItemSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class CountryDetailSerializer(CountrySerializer):
    """Country plus its programs and districts (the values needed to create records)."""

    programs = NamedItemSerializer(many=True, read_only=True)
    districts = NamedItemSerializer(many=True, read_only=True)

    class Meta(CountrySerializer.Meta):
        fields = CountrySerializer.Meta.fields + ["programs", "districts"]


class MembershipSerializer(serializers.ModelSerializer):
    country = serializers.CharField(source="country.name", default=None)

    class Meta:
        model = Membership
        fields = ["country", "role"]


class UserSerializer(serializers.ModelSerializer):
    # Filled by the view with only the memberships the caller is allowed to see.
    memberships = MembershipSerializer(source="visible_memberships", many=True, read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "is_active", "memberships"]
