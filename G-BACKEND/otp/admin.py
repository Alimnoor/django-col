from django.contrib import admin
from .models import OtpCode

@admin.register(OtpCode)
class OtpCodeAdmin(admin.ModelAdmin):
    list_display = ('id', 'code_hash', 'expires_at', 'used_at')
    search_fields = ('user__username', 'code')
    list_filter = ('used_at', 'expires_at')
    readonly_fields = ('expires_at',)
    ordering = ('-expires_at',)