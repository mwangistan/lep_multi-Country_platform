from rest_framework import serializers

from core.models import Country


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
