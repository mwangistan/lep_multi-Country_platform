from django.core.exceptions import ValidationError
from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Country(TimeStampedModel):
    """The tenant. """

    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "countries"

    def __str__(self):
        return self.name


class District(TimeStampedModel):
    """A district within a country."""

    country = models.ForeignKey(
        Country, on_delete=models.PROTECT, related_name="districts", db_index=False
    )
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["country", "name"], name="uniq_district_per_country"),
        ]

    def __str__(self):
        return f"{self.name} ({self.country.name})"


class Program(TimeStampedModel):
    """A program run in a country."""

    country = models.ForeignKey(
        Country, on_delete=models.PROTECT, related_name="programs", db_index=False
    )
    name = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["country", "name"], name="uniq_program_per_country"),
        ]

    def __str__(self):
        return f"{self.name} ({self.country.name})"


class Beneficiary(TimeStampedModel):
    """A person served in a country."""

    country = models.ForeignKey(
        Country, on_delete=models.PROTECT, related_name="beneficiaries", db_index=False
    )
    reference = models.CharField(max_length=50)

    class Meta:
        ordering = ["reference"]
        verbose_name_plural = "beneficiaries"
        constraints = [
            models.UniqueConstraint(
                fields=["country", "reference"], name="uniq_beneficiary_ref_per_country"
            ),
        ]

    def __str__(self):
        return f"{self.reference} ({self.country.name})"


class RecordStatus(models.TextChoices):
    REGISTERED = "registered", "Registered"
    VERIFIED = "verified", "Verified"
    ENROLLED = "enrolled", "Enrolled"

class OperationalRecord(TimeStampedModel):
    """A beneficiary's registration in one of a country's programs."""

    country = models.ForeignKey(
        Country, on_delete=models.PROTECT, related_name="records", db_index=False
    )
    beneficiary = models.ForeignKey(
        Beneficiary, on_delete=models.PROTECT, related_name="records", db_index=False
    )
    district = models.ForeignKey(District, on_delete=models.PROTECT, related_name="records")
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="records")
    status = models.CharField(
        max_length=20, choices=RecordStatus.choices, default=RecordStatus.REGISTERED
    )
    registration_date = models.DateField()

    class Meta:
        ordering = ["-registration_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["beneficiary", "program"], name="uniq_beneficiary_per_program"
            ),
        ]
        indexes = [
            models.Index(fields=["country", "status"], name="record_country_status_idx"),
            models.Index(
                fields=["country", "-registration_date"], name="record_country_regdate_idx"
            ),
        ]

    def __str__(self):
        return f"{self.beneficiary.reference} - {self.program}"

    def clean(self):
        errors = {}
        if (
            self.country_id
            and self.beneficiary_id
            and self.beneficiary.country_id != self.country_id
        ):
            errors["beneficiary"] = "Beneficiary does not belong to the record's country."
        if self.country_id and self.district_id and self.district.country_id != self.country_id:
            errors["district"] = "District does not belong to the record's country."
        if self.country_id and self.program_id and self.program.country_id != self.country_id:
            errors["program"] = "Program does not belong to the record's country."
        if errors:
            raise ValidationError(errors)
