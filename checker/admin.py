from django.contrib import admin

from .models import SEOSettings


@admin.register(SEOSettings)
class SEOSettingsAdmin(admin.ModelAdmin):
    list_display = ("site_name", "is_active", "ready", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("site_name", "title", "keywords")

    def ready(self, obj):
        return obj.is_ready()

    ready.boolean = True
    ready.short_description = "SEO Ready"
