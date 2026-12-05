from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Beneficiary, Country, District, Membership, OperationalRecord, Program, User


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


class MembershipInline(admin.TabularInline):
    model = Membership
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = [MembershipInline]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "country")
    list_filter = ("role", "country")
    search_fields = ("user__username",)
    list_select_related = ("user", "country")
