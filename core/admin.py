from django.contrib import admin

from .models import Beneficiary, Country, District, OperationalRecord, Program


class DistrictInline(admin.TabularInline):
    model = District
    extra = 0


class ProgramInline(admin.TabularInline):
    model = Program
    extra = 0


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    inlines = [ProgramInline, DistrictInline]


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ("name", "country")
    list_filter = ("country",)
    search_fields = ("name",)
    list_select_related = ("country",)


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ("name", "country", "is_active")
    list_filter = ("country", "is_active")
    search_fields = ("name",)
    list_select_related = ("country",)


@admin.register(Beneficiary)
class BeneficiaryAdmin(admin.ModelAdmin):
    list_display = ("reference", "country")
    list_filter = ("country",)
    search_fields = ("reference",)
    list_select_related = ("country",)


@admin.register(OperationalRecord)
class OperationalRecordAdmin(admin.ModelAdmin):
    list_display = ("beneficiary", "country", "program", "district", "status", "registration_date")
    list_filter = ("country", "status", "program")
    search_fields = ("beneficiary__reference",)
    date_hierarchy = "registration_date"
    list_select_related = ("country", "program", "district", "beneficiary__country")
    autocomplete_fields = ("beneficiary", "district", "program")
