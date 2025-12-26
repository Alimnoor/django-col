from django.contrib import admin
from .models import Profile

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "first_name", "sex", "date_of_birth", "country", "city", "location", "is_basic_complete")
    list_filter = ("sex", "country", "city")
    search_fields = ("user__email", "user__phone", "full_name")
    readonly_fields = ("created_at", "updated_at")

    def get_readonly_fields(self, request, obj=None):
        ro = list(super().get_readonly_fields(request, obj))
        # Make sex read-only after creation (UI guard; model still enforces)
        if obj:
            ro.append("sex")
        return ro
