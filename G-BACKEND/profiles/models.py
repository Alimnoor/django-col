from __future__ import annotations
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models
from django.utils import timezone
import uuid
import os
User = settings.AUTH_USER_MODEL
AGE_MIN = 18

class Sex(models.TextChoices):
    MALE = "M", "Male"
    FEMALE = "F", "Female"

def profile_image_upload_to(instance: "Profile", filename: str) -> str:
    ext = filename.split('.')[-1]
    unique_name = f"{uuid.uuid4()}.{ext}"
    return f"profile_picture/{instance.user_id}/{unique_name}"

class Profile(models.Model):
    """
    Basic profile attached to geo entities.
    - sex is immutable after creation
    - must be 18+ years old
    - city must belong to country
    - location (optional) must belong to city
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")

    profile_picture = models.ImageField(upload_to=profile_image_upload_to, blank=True, null=True)
    first_name = models.CharField(max_length=20)
    last_name = models.CharField(max_length=20)

    sex = models.CharField(max_length=1, choices=Sex.choices)

    date_of_birth = models.DateField()
    short_bio = models.CharField(
        max_length=150,
        validators=[MaxLengthValidator(150)],
        blank=True,
        help_text="Up to 150 characters.",
    )

    # Geo: required country & city, optional location
    country = models.ForeignKey("geo.Country", on_delete=models.PROTECT, related_name="profiles")
    city = models.ForeignKey("geo.City", on_delete=models.PROTECT, related_name="profiles")
    location = models.ForeignKey(
        "geo.Location", on_delete=models.PROTECT, related_name="profiles",
        null=True, blank=True, help_text="Optional neighborhood/estate/area."
    )

    # Optional free-text hint (e.g., street/estate) – 70 chars
    address_hint = models.CharField(
        max_length=70, blank=True,
        help_text="Optional specific location text (street/estate); max 70 chars."
    )

    # Completion flag you can set once required fields are filled/verified
    is_basic_complete = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["country"]),
            models.Index(fields=["city"]),
        ]

    def __str__(self) -> str:
        return f"Profile<{self.user}>"

    @property
    def age(self) -> int:
        today = timezone.now().date()
        return (today.year - self.date_of_birth.year) - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    # ---- Validation rules ----
    def clean(self):
        # 1) Sex immutable after creation
        if self.pk:
            old = Profile.objects.only("sex").get(pk=self.pk)
            if old.sex != self.sex:
                raise ValidationError({"sex": "Sex cannot be changed once set."})

        # 2) Age >= 18
        if self.date_of_birth:
            if self.age < AGE_MIN:
                raise ValidationError({"date_of_birth": f"You must be at least {AGE_MIN} years old."})

        # 3) City must belong to Country
        if self.city_id and self.country_id:
            if self.city.country_id != self.country_id:
                raise ValidationError({"city": "Selected city must belong to the selected country."})

        # 4) Location (if provided) must belong to City
        if self.location_id and self.city_id:
            if self.location.city_id != self.city_id:
                raise ValidationError({"location": "Selected location must belong to the selected city."})
        # 5) Clean profile image old file on change
    def save(self, *args, **kwargs):
        # delete old image if new one is uploaded
        try:
            old = Profile.objects.get(pk=self.pk)
            if old.profile_image and old.profile_image != self.profile_image:
                if os.path.isfile(old.profile_image.path):
                    os.remove(old.profile_image.path)
        except Profile.DoesNotExist:
            pass
        super().save(*args, **kwargs)

    # Ensure model-level clean() is executed even outside ModelForms
    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

# profile questions ---------------------------------------------



class Education(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class ProfileQuestion(models.Model):
    class MaritalStatus(models.TextChoices):
        SINGLE = "SINGLE", "Single"
        DIVORCED = "DIVORCED", "Divorced"
        WIDOWED = "WIDOWED", "Widowed"
        SEPARATED = "SEPARATED", "Separated"
        NOT_PREFERRED = "NOT_PREFERRED", "Prefer not to say"

    class PolygamyChoice(models.TextChoices):
        YES = "YES", "Yes"
        NO = "NO", "No"
        NOT_PREFERRED = "NOT_PREFERRED", "Prefer not to say"

    class ReligiousStatus(models.TextChoices):
        PRACTICING = "PRACTICING", "Practicing"
        SHEEKH = "SHEEKH", "Sheekh"
        SHEEKHAT = "SHEEKHAT", "Sheekhat"
        CALIIM = "CALIIM", "Caliim"
        NOT_PREFERRED = "NOT_PREFERRED", "Prefer not to say"

    class QuranLevel(models.TextChoices):
        LEARNING = "LEARNING", "Learning"
        BASIC = "BASIC", "Basic"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        HAFIDH = "HAFIDH", "Hafidh"
        NOT_PREFERRED = "NOT_PREFERRED", "Prefer not to say"

    class DressingCode(models.TextChoices):
        MODESTY = "MODESTY", "Modesty"
        HIJABI = "HIJABI", "Hijabi"
        NIQAABI = "NIQAABI", "Niqabi"
        ISLAMIC_DRESS = "ISLAMIC_DRESS", "Islamic Dress"
        NOT_PREFERRED = "NOT_PREFERRED", "Prefer not to say"

    # Link to Profile
    profile = models.OneToOneField("Profile", on_delete=models.CASCADE, related_name="questions")

    marital_status = models.CharField(max_length=20, choices=MaritalStatus.choices, null=True, blank=True)
    open_to_polygamy = models.CharField(max_length=20, choices=PolygamyChoice.choices, null=True, blank=True)
    religious_status = models.CharField(max_length=20, choices=ReligiousStatus.choices, null=True, blank=True)

    # many-to-many for education
    education_background = models.ManyToManyField("Education", blank=True)

    quran_level = models.CharField(max_length=20, choices=QuranLevel.choices, null=True, blank=True)
    dressing_code = models.CharField(max_length=20, choices=DressingCode.choices, null=True, blank=True)

    married_before = models.BooleanField(null=True, blank=True)
    has_children = models.BooleanField(null=True, blank=True)

    def incomplete_fields(self):
        incomplete = []
        fields_to_check = [
            "marital_status",
            "open_to_polygamy",
            "religious_status",
            "quran_level",
            "dressing_code",
            "married_before",
            "has_children",
        ]
        for field in fields_to_check:
            value = getattr(self, field)
            if value in [None, "NOT_PREFERRED"]:
                incomplete.append(field)
        if self.education_background.count() == 0:
            incomplete.append("education_background")
        return incomplete

    def __str__(self):
        return f"Profile Questions for {self.profile.user.email}"
