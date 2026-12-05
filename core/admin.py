from django.contrib import admin

from .models import Country, District, Program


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
