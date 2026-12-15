from django.contrib import admin
from .models import ItemReport, ClaimRequest
@admin.register(ItemReport)
class ItemReportAdmin(admin.ModelAdmin):
    list_display = ("title", "item_type", "category", "location", "status", "reported_by", "created_at")
    list_filter = ("item_type", "status", "category")
    search_fields = ("title", "description", "location")
@admin.register(ClaimRequest)
class ClaimRequestAdmin(admin.ModelAdmin):
    list_display = ("item", "claimant", "status", "created_at")
    list_filter = ("status",)
