from django.contrib import admin
from .models import Country, City, Location

@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "latitude", "longitude")
    search_fields = ("name",)
    ordering = ("name",)

class LocationInline(admin.TabularInline):
    model = Location
    extra = 0

@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "country", "latitude", "longitude")
    list_filter = ("country",)
    search_fields = ("name", "country__name")
    inlines = [LocationInline]

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "country_name", "latitude", "longitude")
    list_filter = ("city__country", "city")
    search_fields = ("name", "city__name", "city__country__name")

    def country_name(self, obj):
        return obj.city.country.name
    country_name.short_description = "Country"
