from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="SEOSettings",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("site_name", models.CharField(default="PriceNinja AI", max_length=120)),
                ("title", models.CharField(max_length=200)),
                ("description", models.TextField(blank=True)),
                ("keywords", models.TextField(blank=True)),
                ("og_title", models.CharField(blank=True, max_length=200)),
                ("og_description", models.TextField(blank=True)),
                ("og_image", models.URLField(blank=True)),
                ("twitter_card", models.CharField(default="summary_large_image", max_length=50)),
                ("twitter_title", models.CharField(blank=True, max_length=200)),
                ("twitter_description", models.TextField(blank=True)),
                ("twitter_image", models.URLField(blank=True)),
                ("canonical_url", models.URLField(blank=True)),
                ("robots", models.CharField(default="index,follow", max_length=100)),
                ("google_site_verification", models.CharField(blank=True, max_length=200)),
                ("is_active", models.BooleanField(default=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
    ]
