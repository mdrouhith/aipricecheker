from django.db import models


class SEOSettings(models.Model):
    site_name = models.CharField(max_length=120, default="PriceNinja AI")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    keywords = models.TextField(blank=True)
    og_title = models.CharField(max_length=200, blank=True)
    og_description = models.TextField(blank=True)
    og_image = models.URLField(blank=True)
    twitter_card = models.CharField(max_length=50, default="summary_large_image")
    twitter_title = models.CharField(max_length=200, blank=True)
    twitter_description = models.TextField(blank=True)
    twitter_image = models.URLField(blank=True)
    canonical_url = models.URLField(blank=True)
    robots = models.CharField(max_length=100, default="index,follow")
    google_site_verification = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.site_name or "SEO Settings"

    def is_ready(self):
        return bool(self.title and self.description and self.keywords)
