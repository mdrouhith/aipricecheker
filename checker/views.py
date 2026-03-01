from django.core.cache import cache
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
import os

from .models import SEOSettings
from .services.aggregator import get_price_summary


def _default_ai_summary():
    return {
        "verdict": "",
        "verdict_bangla": "",
        "quoted_price": 0,
        "fair_price_min": 0,
        "fair_price_max": 0,
        "overpaying_amount": 0,
        "saveable_amount": 0,
        "ai_explanation": "",
        "ai_explanation_bangla": "",
        "better_deals": [],
        "fake_risk": {
            "probability": 0,
            "risk_level": "",
            "reason": "",
            "inspection_checklist": [],
        },
        "grey_market": {
            "is_grey_market": False,
            "official_bd_available": False,
            "risks": [],
            "import_option_available": False,
        },
        "buyer_checklist": [],
        "price_trend": "",
        "best_time_to_buy": "",
        "similar_products": [],
    }


def _merge_ai_summary(value):
    base = _default_ai_summary()
    if isinstance(value, dict):
        base.update(value)
        fake_risk = base.get("fake_risk") if isinstance(base.get("fake_risk"), dict) else {}
        default_fake = _default_ai_summary()["fake_risk"]
        default_fake.update(fake_risk)
        base["fake_risk"] = default_fake
        grey_market = base.get("grey_market") if isinstance(base.get("grey_market"), dict) else {}
        default_grey = _default_ai_summary()["grey_market"]
        default_grey.update(grey_market)
        base["grey_market"] = default_grey
    return base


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

    context["ai_summary"] = _merge_ai_summary(context.get("ai_summary"))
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
