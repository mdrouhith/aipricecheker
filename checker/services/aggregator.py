from dataclasses import asdict
import os
from typing import Any, Dict, List, Optional, Tuple

from .openrouter_client import summarize_with_openrouter
from .serpapi_client import fetch_market_results


def _normalize_products(items) -> List[Dict[str, Any]]:
    normalized = []
    for item in items:
        data = asdict(item)
        normalized.append(
            {
                "title": data.get("title") or "",
                "price": data.get("price_text") or "",
                "price_value": data.get("price_value"),
                "currency": data.get("currency"),
                "source": data.get("source") or "",
                "link": data.get("link") or "",
                "rating": data.get("rating"),
                "reviews": data.get("reviews"),
                "image_url": data.get("image_url"),
            }
        )
    return normalized


def get_price_summary(query: str, user_price: str, scope: str, condition: str, language: str) -> Dict[str, Any]:
    items, source_errors = fetch_market_results(query, scope)
    normalized = _normalize_products(items)
    pricing = _calculate_pricing(normalized, user_price, scope)
    ai_payload = _build_ai_payload(query, user_price, scope, condition, pricing, language)
    ai_summary = summarize_with_openrouter(ai_payload, normalized, pricing) if normalized else {}
    cheapest = _get_cheapest(normalized)
    return {
        "items": normalized,
        "ai_summary": ai_summary,
        "cheapest": cheapest,
        "pricing": pricing,
        "source_errors": source_errors,
    }


def _get_cheapest(items: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    priced = [item for item in items if isinstance(item.get("price_value"), (int, float))]
    if not priced:
        return None
    return sorted(priced, key=lambda x: x["price_value"])[0]


def _calculate_pricing(items: List[Dict[str, Any]], user_price: str, scope: str) -> Dict[str, Any]:
    rates = _load_rates()
    prices_bdt = []
    for item in items:
        price_value = item.get("price_value")
        currency = item.get("currency")
        price_bdt = _convert_to_bdt(price_value, currency, rates, scope)
        if isinstance(price_bdt, (int, float)):
            prices_bdt.append(price_bdt)
            item["price_bdt"] = price_bdt

    fair_min, fair_max = _fair_range(prices_bdt)
    user_value = _parse_user_price(user_price)
    overpay_bdt, score = _overprice(user_value, fair_min, fair_max)
    return {
        "fair_price_min_bdt": fair_min,
        "fair_price_max_bdt": fair_max,
        "overpay_bdt": overpay_bdt,
        "overprice_score": score,
        "rates_available": rates,
    }


def _load_rates() -> Dict[str, float]:
    rates = {}
    for code in ["USD", "EUR", "GBP"]:
        raw = os.getenv(f"{code}_BDT_RATE", "").strip()
        if raw:
            try:
                rates[code] = float(raw)
            except ValueError:
                continue
    return rates


def _convert_to_bdt(
    price_value: Optional[float],
    currency: Optional[str],
    rates: Dict[str, float],
    scope: str,
) -> Optional[float]:
    if not isinstance(price_value, (int, float)):
        return None
    if currency == "BDT":
        return float(price_value)
    if scope == "bangladesh" and currency is None:
        return float(price_value)
    if currency in rates:
        return float(price_value) * rates[currency]
    return None


def _fair_range(prices_bdt: List[float]) -> Tuple[Optional[float], Optional[float]]:
    if not prices_bdt:
        return None, None
    prices_bdt.sort()
    return prices_bdt[0], prices_bdt[-1]


def _parse_user_price(user_price: str) -> Optional[float]:
    if not user_price:
        return None
    cleaned = "".join(ch for ch in user_price if ch.isdigit() or ch == ".")
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def _overprice(
    user_price: Optional[float],
    fair_min: Optional[float],
    fair_max: Optional[float],
) -> Tuple[Optional[float], Optional[int]]:
    if user_price is None or fair_min is None or fair_max is None:
        return None, None
    midpoint = (fair_min + fair_max) / 2
    if midpoint <= 0:
        return None, None
    overpay = user_price - midpoint
    score = int(max(0, min(100, (overpay / midpoint) * 100)))
    return round(overpay, 2), score


def _build_ai_payload(
    query: str,
    user_price: str,
    scope: str,
    condition: str,
    pricing: Dict[str, Any],
    language: str,
) -> Dict[str, Any]:
    quoted_price = _parse_user_price(user_price)
    if quoted_price is None:
        quoted_price = pricing.get("fair_price_max_bdt") or pricing.get("fair_price_min_bdt") or 0
    market = scope if scope in {"bangladesh", "global"} else "both"
    return {
        "feature": "price_check",
        "product": query,
        "quoted_price": quoted_price,
        "market": market,
        "condition": condition or "new",
        "language": language,
    }
