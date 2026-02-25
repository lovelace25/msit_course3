from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Asset, MaintenanceLog

admin.site.register(User, UserAdmin)
admin.site.register(Asset)

@admin.register(MaintenanceLog)
class MaintenanceLogAdmin(admin.ModelAdmin):
    list_display = ['asset', 'service_date', 'cost', 'created_at']
    list_filter = ['service_date', 'asset__asset_type']
    search_fields = ['asset__name', 'description']