from django.contrib import admin
from .models import User
# Register your models here.
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "phone", "is_verified", "is_active", "is_staff", "date_joined")
    search_fields = ("email", "phone")
    list_filter = ("is_verified", "is_active", "is_staff")
    ordering = ("-date_joined",)
    readonly_fields = ("id", "date_joined", "last_login")