from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from core.access import writable_countries

from core.models import (
    Beneficiary,
    Country,
    District,
    Membership,
    OperationalRecord,
    Program,
    User,
)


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


class RecordSerializer(serializers.ModelSerializer):
    beneficiary_reference = serializers.CharField(source="beneficiary.reference", max_length=50)
    country_name = serializers.CharField(source="country.name", read_only=True)
    program_name = serializers.CharField(source="program.name", read_only=True)
    district_name = serializers.CharField(source="district.name", read_only=True)

    class Meta:
        model = OperationalRecord
        fields = [
            "id",
            "country",
            "country_name",
            "beneficiary_reference",
            "program",
            "program_name",
            "district",
            "district_name",
            "status",
            "registration_date",
            "created_at",
        ]
        read_only_fields = ["created_at"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request is not None:
            # Only the user's own countries (and their programs/districts) are accepted;
            # anything else is rejected as an unknown id.
            countries = writable_countries(request.user)
            fields["country"].queryset = countries
            fields["program"].queryset = Program.objects.filter(country__in=countries)
            fields["district"].queryset = District.objects.filter(country__in=countries)
        return fields

    def validate_registration_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Registration date cannot be in the future.")
        return value

    def validate(self, attrs):
        country, program, district = attrs["country"], attrs["program"], attrs["district"]
        errors = {}
        if program.country_id != country.id:
            errors["program"] = "Program does not belong to this country."
        if district.country_id != country.id:
            errors["district"] = "District does not belong to this country."
        if errors:
            raise serializers.ValidationError(errors)

        reference = attrs["beneficiary"]["reference"].strip()
        if not reference:
            raise serializers.ValidationError({"beneficiary_reference": "This field may not be blank."})
        if OperationalRecord.objects.filter(
            country=country, program=program, beneficiary__reference=reference
        ).exists():
            raise serializers.ValidationError(
                {"beneficiary_reference": "This beneficiary is already registered in this program."}
            )
        attrs["beneficiary"]["reference"] = reference
        return attrs

    def create(self, validated_data):
        reference = validated_data.pop("beneficiary")["reference"]
        try:
            with transaction.atomic():
                beneficiary, _ = Beneficiary.objects.get_or_create(
                    country=validated_data["country"], reference=reference
                )
                return OperationalRecord.objects.create(beneficiary=beneficiary, **validated_data)
        except IntegrityError:
            raise serializers.ValidationError(
                {"beneficiary_reference": "This beneficiary is already registered in this program."}
            )
