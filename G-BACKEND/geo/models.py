from __future__ import annotations
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import UniqueConstraint
from django.db.models.functions import Lower

LAT_VALIDATORS = [MinValueValidator(-90.0), MaxValueValidator(90.0)]
LON_VALIDATORS = [MinValueValidator(-180.0), MaxValueValidator(180.0)]

def clean_lat_lon(lat: float | None, lon: float | None):
    if lat is None or lon is None:
        return
    if not (-90.0 <= float(lat) <= 90.0):
        raise ValidationError({"latitude": "Latitude must be between -90 and 90."})
    if not (-180.0 <= float(lon) <= 180.0):
        raise ValidationError({"longitude": "Longitude must be between -180 and 180."})

class Country(models.Model):
    name = models.CharField(max_length=80, unique=False)  # CI-unique via constraint below
    # Optional ISO codes (uncomment if you want)
    # iso2 = models.CharField(max_length=2, unique=True, blank=True)
    # iso3 = models.CharField(max_length=3, unique=True, blank=True)

    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=LAT_VALIDATORS)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=LON_VALIDATORS)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(Lower("name"), name="country_name_ci_idx"),
        ]
        constraints = [
            # Case-insensitive uniqueness for country name
            UniqueConstraint(Lower("name"), name="country_name_ci_uniq"),
        ]

    def clean(self):
        clean_lat_lon(self.latitude, self.longitude)

    def __str__(self) -> str:
        return self.name


class City(models.Model):
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="cities")
    name = models.CharField(max_length=80)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=LAT_VALIDATORS)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=LON_VALIDATORS)

    class Meta:
        ordering = ["country__name", "name"]
        indexes = [
            models.Index(fields=["country"], name="city_country_idx"),
            models.Index(Lower("name"), name="city_name_ci_idx"),
            models.Index(Lower("name"), "country", name="city_name_country_ci_idx"),
        ]
        constraints = [
            # City name is unique per country (case-insensitive)
            UniqueConstraint(Lower("name"), "country", name="city_name_country_ci_uniq"),
        ]

    def clean(self):
        clean_lat_lon(self.latitude, self.longitude)

    def __str__(self) -> str:
        return f"{self.name}, {self.country}"


class Location(models.Model):
    """
    Neighborhood / estate / area. Optional in user flows.
    """
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="locations")
    name = models.CharField(max_length=80)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=LAT_VALIDATORS)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, validators=LON_VALIDATORS)

    class Meta:
        ordering = ["city__country__name", "city__name", "name"]
        indexes = [
            models.Index(fields=["city"], name="loc_city_idx"),
            models.Index(Lower("name"), name="loc_name_ci_idx"),
            models.Index(Lower("name"), "city", name="loc_name_city_ci_idx"),
        ]
        constraints = [
            # Location name is unique within its city (case-insensitive)
            UniqueConstraint(Lower("name"), "city", name="loc_name_city_ci_uniq"),
        ]

    def clean(self):
        clean_lat_lon(self.latitude, self.longitude)

    def __str__(self) -> str:
        return f"{self.name} • {self.city}"
