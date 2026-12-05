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
