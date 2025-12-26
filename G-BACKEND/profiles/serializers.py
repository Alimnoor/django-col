from __future__ import annotations
from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError

from geo.models import Country, City, Location
from .models import Profile, Sex, ProfileQuestion, Education



class ProfileSerializer(serializers.ModelSerializer):
    # Write by FK ids
    country = serializers.PrimaryKeyRelatedField(queryset=Country.objects.all())
    city = serializers.PrimaryKeyRelatedField(queryset=City.objects.select_related("country").all())
    location = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.select_related("city", "city__country").all(),
        allow_null=True, required=False
    )

    # Helpful read-only extras
    country_name = serializers.CharField(source="country.name", read_only=True)
    city_name = serializers.CharField(source="city.name", read_only=True)
    location_name = serializers.CharField(source="location.name", read_only=True)
    sex_display = serializers.CharField(source="get_sex_display", read_only=True)

    class Meta:
        model = Profile
        fields = [
            "id",
            "profile_picture",
            "first_name",
            "last_name",
            "sex",
            "sex_display",
            "date_of_birth",
            "short_bio",
            "country", "country_name",
            "city", "city_name",
            "location", "location_name",
            "address_hint",
            "is_basic_complete",
            "created_at", "updated_at",
        ]
        read_only_fields = ["is_basic_complete", "created_at", "updated_at"]

    # ---- High-level validation (before model.clean) ----
    def validate(self, attrs):
        # We need current instance values for cross-field checks
        instance: Profile | None = getattr(self, "instance", None)

        country = attrs.get("country", getattr(instance, "country", None))
        city = attrs.get("city", getattr(instance, "city", None))
        location = attrs.get("location", getattr(instance, "location", None))

        # 1) City must belong to Country
        if city and country and city.country_id != country.id:
            raise serializers.ValidationError({"city": "Selected city must belong to the selected country."})

        # 2) Location (if provided) must belong to City
        if location and city and location.city_id != city.id:
            raise serializers.ValidationError({"location": "Selected location must belong to the selected city."})

        return attrs
    
    def create(self, validated_data):
        # accept user passed from view, or fall back to request.user
        user = validated_data.pop("user", None)
        if user is None:
            req = self.context.get("request")
            if req and req.user and req.user.is_authenticated:
                user = req.user

        if user is None:
            # hard guard: cannot create without an authenticated user
            raise serializers.ValidationError({"detail": "Authentication required."})

        try:
            obj = Profile(user=user, **validated_data)
            obj.full_clean()   # age, geo, immutability checks
            obj.save()
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict or e.messages)
        return obj



    def update(self, instance, validated_data):
        # Prevent changing sex after creation (friendly serializer-level error)
        if "sex" in validated_data and validated_data["sex"] != instance.sex:
            raise serializers.ValidationError({"sex": "Sex cannot be changed once set."})

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        # Auto-maintain 'is_basic_complete' (tweak the rule if you like)
        required_ok = all([
            bool(instance.full_name),
            bool(instance.sex),
            bool(instance.date_of_birth),
            bool(instance.country_id),
            bool(instance.city_id),
        ])
        instance.is_basic_complete = required_ok

        try:
            instance.full_clean()  # will re-check age, geo consistency, etc.
            instance.save()
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.message_dict or e.messages)
        return instance

# profile questions ---------------------------------------------

class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = ["id", "name"]

class ProfileQuestionSerializer(serializers.ModelSerializer):
    # Use PKs for simple writes; you can switch to nested if you prefer
    education_background = serializers.PrimaryKeyRelatedField(
        queryset=Education.objects.all(), many=True, required=False
    )
    # Nice read-only helpers
    incomplete_fields = serializers.SerializerMethodField(read_only=True)
    completion_percent = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ProfileQuestion
        fields = [
            "id",
            "marital_status",
            "open_to_polygamy",
            "religious_status",
            "education_background",
            "quran_level",
            "dressing_code",
            "married_before",
            "has_children",
            "incomplete_fields",
            "completion_percent",
        ]

    def get_incomplete_fields(self, obj) -> list[str]:
        return obj.incomplete_fields()

    def get_completion_percent(self, obj) -> int:
        # 8 questions total (education_background counts as 1)
        total = 8
        missing = len(obj.incomplete_fields())
        return int(round((total - missing) / total * 100))

    def create(self, validated_data):
        # We upsert into the single row tied to the user’s profile
        request = self.context["request"]
        profile = request.user.profile
        education = validated_data.pop("education_background", None)

        obj, created = ProfileQuestion.objects.get_or_create(
            profile=profile, defaults=validated_data
        )
        if not created:
            for k, v in validated_data.items():
                setattr(obj, k, v)
            obj.save()

        if education is not None:
            obj.education_background.set(education)
        return obj

    def update(self, instance, validated_data):
        education = validated_data.pop("education_background", None)
        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()
        if education is not None:
            instance.education_background.set(education)
        return instance
