from django.core.cache import cache
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
import os

from .models import SEOSettings
from .services.aggregator import get_price_summary


@require_http_methods(["GET", "POST"])
def price_checker_view(request):
    context = {
        "query": "",
        "user_price": "",
        "scope": "global",
        "condition": "new",
        "items": [],
        "ai_summary": {},
        "cheapest": None,
        "pricing": {},
        "source_errors": [],
        "error": "",
        "seo": None,
        "seo_ready": False,
        "canonical_url": request.build_absolute_uri(request.path),
    }
    seo = _get_seo_settings()
    if seo:
        context["seo"] = seo
        context["seo_ready"] = seo.is_ready()
        if seo.canonical_url:
            context["canonical_url"] = seo.canonical_url

    if request.method == "POST":
        query = (request.POST.get("query") or "").strip()
        user_price = (request.POST.get("user_price") or "").strip()
        scope = (request.POST.get("scope") or "global").strip()
        condition = (request.POST.get("condition") or "new").strip()
        context.update({"query": query, "user_price": user_price, "scope": scope, "condition": condition})

        serpapi_key = os.getenv("SERPAPI_API_KEY", "").strip()
        serper_key = os.getenv("SERPER_API_KEY", "").strip()
        if not serpapi_key and not serper_key:
            context["error"] = "SERPAPI_API_KEY বা SERPER_API_KEY সেট করা হয়নি"
            return render(request, "checker/index.html", context)

        try:
            language = "bn" if _is_bangla(query) else "en"
            cache_key = f"price:{query}:{user_price}:{scope}:{condition}:{language}"
            summary = cache.get(cache_key)
            if summary is None:
                summary = get_price_summary(query, user_price, scope, condition, language)
                cache.set(cache_key, summary, 300)
            context.update(summary)
            if not context["items"] and context.get("source_errors"):
                context["error"] = "ডেটা পাওয়া যায়নি, সার্চ সোর্স চেক করুন"
        except Exception:
            context["error"] = "ডেটা লোড করতে সমস্যা হয়েছে, আবার চেষ্টা করুন"

    return render(request, "checker/index.html", context)


def _is_bangla(text: str) -> bool:
    return any("\u0980" <= ch <= "\u09FF" for ch in text)


def _get_seo_settings():
    seo = cache.get("seo:active")
    if seo is not None:
        return seo
    seo = SEOSettings.objects.filter(is_active=True).order_by("-updated_at").first()
    cache.set("seo:active", seo, 300)
    return seo
