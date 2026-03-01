from django.urls import path

from .views import price_checker_view


urlpatterns = [
    path("", price_checker_view, name="price_checker"),
]
