import os
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

import requests


@dataclass
class PriceItem:
    title: str
    price_text: str
    price_value: Optional[float]
    currency: Optional[str]
    source: str
    link: str
    rating: Optional[float]
    reviews: Optional[int]
    image_url: Optional[str] = None


def _parse_price_value(price_text: str) -> Optional[float]:
    if not price_text:
        return None
    digits = re.findall(r"[\d,.]+", price_text.replace("৳", ""))
    if not digits:
        return None
    value = digits[0].replace(",", "")
    try:
        return float(value)
    except ValueError:
        return None


def _detect_currency(price_text: str) -> Optional[str]:
    lowered = price_text.lower()
    if "৳" in price_text or "bdt" in lowered or "tk" in lowered:
        return "BDT"
    if "$" in price_text or "usd" in lowered or "us$" in lowered:
        return "USD"
    if "€" in price_text or "eur" in lowered:
        return "EUR"
    if "£" in price_text or "gbp" in lowered:
        return "GBP"
    return None


def fetch_market_results(query: str, scope: str) -> Tuple[List[PriceItem], List[str]]:
    items: List[PriceItem] = []
    errors: List[str] = []
    serpapi_items, serpapi_error = _fetch_serpapi_results(query, scope)
    if serpapi_error:
        errors.append(serpapi_error)
    items.extend(serpapi_items)
    serper_items, serper_errors = _fetch_serper_results(query, scope)
    errors.extend(serper_errors)
    items.extend(serper_items)
    return _dedupe_items(items), errors


def _fetch_serpapi_results(query: str, scope: str) -> Tuple[List[PriceItem], Optional[str]]:
    api_key = os.getenv("SERPAPI_API_KEY", "").strip()
    if not api_key:
        return [], None

    if scope == "both":
        items_bd, error_bd = _fetch_serpapi_results(query, "bangladesh")
        items_gl, error_gl = _fetch_serpapi_results(query, "global")
        errors = [error for error in [error_bd, error_gl] if error]
        return items_bd + items_gl, " / ".join(errors) if errors else None

    params = {
        "engine": os.getenv("SERPAPI_ENGINE", "google_shopping"),
        "q": query,
        "api_key": api_key,
    }
    if scope == "bangladesh":
        params.update({"gl": "bd", "hl": "bn"})
    else:
        params.update({"gl": "us", "hl": "en"})

    try:
        response = requests.get("https://serpapi.com/search.json", params=params, timeout=12)
        response.raise_for_status()
        data = response.json()
        results = data.get("shopping_results", []) or []

        items: List[PriceItem] = []
        for entry in results:
            title = entry.get("title") or ""
            price_text = entry.get("price") or ""
            extracted_price = entry.get("extracted_price")
            price_value = extracted_price if isinstance(extracted_price, (int, float)) else _parse_price_value(price_text)
            currency = _detect_currency(price_text)
            
            link = entry.get("link")
            if not link:
                # Fallback to a search link if direct link is missing
                link = f"https://www.google.com/search?q={title}"

            items.append(
                PriceItem(
                    title=title,
                    price_text=price_text,
                    price_value=price_value,
                    currency=currency,
                    source=entry.get("source") or "Google Shopping",
                    link=link,
                    rating=entry.get("rating"),
                    reviews=entry.get("reviews"),
                    image_url=entry.get("thumbnail"),
                )
            )
        return items, None
    except (requests.RequestException, ValueError):
        return [], "SERPAPI ডেটা পাওয়া যায়নি"


def _fetch_serper_results(query: str, scope: str) -> Tuple[List[PriceItem], List[str]]:
    api_key = os.getenv("SERPER_API_KEY", "").strip()
    if not api_key:
        return [], []

    sources = _serper_sources(query, scope)
    items: List[PriceItem] = []
    errors: List[str] = []
    for source_name, source_query in sources:
        try:
            results = _serper_search(source_query, api_key)
        except requests.RequestException:
            errors.append(f"{source_name} ডেটা পাওয়া যায়নি")
            continue
        for entry in results:
            title = entry.get("title") or ""
            snippet = entry.get("snippet") or ""
            link = entry.get("link")
            if not link:
                link = f"https://www.google.com/search?q={title}"

            price_text = _extract_price_text(f"{title} {snippet}")
            price_value = _parse_price_value(price_text)
            currency = _detect_currency(price_text)
            image_url = entry.get("imageUrl") or entry.get("thumbnail")
            items.append(
                PriceItem(
                    title=title,
                    price_text=price_text,
                    price_value=price_value,
                    currency=currency,
                    source=source_name,
                    link=link,
                    rating=None,
                    reviews=None,
                    image_url=image_url,
                )
            )
    return items, errors


def _serper_sources(query: str, scope: str) -> List[Tuple[str, str]]:
    if scope == "bangladesh":
        return [
            ("Daraz", f"site:daraz.com.bd {query}"),
            ("StarTech", f"site:startech.com.bd {query}"),
            ("Ryans", f"site:ryans.com {query}"),
            ("Pickaboo", f"site:pickaboo.com {query}"),
            ("Transcom", f"site:transcomdigital.com {query}"),
        ]
    if scope == "both":
        return [
            ("Daraz", f"site:daraz.com.bd {query}"),
            ("StarTech", f"site:startech.com.bd {query}"),
            ("Ryans", f"site:ryans.com {query}"),
            ("Pickaboo", f"site:pickaboo.com {query}"),
            ("Transcom", f"site:transcomdigital.com {query}"),
            ("Amazon", f"site:amazon.com {query}"),
            ("eBay", f"site:ebay.com {query}"),
            ("BestBuy", f"site:bestbuy.com {query}"),
        ]
    return [
        ("Amazon", f"site:amazon.com {query}"),
        ("eBay", f"site:ebay.com {query}"),
        ("BestBuy", f"site:bestbuy.com {query}"),
    ]


def _serper_search(query: str, api_key: str) -> List[dict]:
    response = requests.post(
        "https://google.serper.dev/search",
        headers={
            "X-API-KEY": api_key,
            "Content-Type": "application/json",
        },
        json={"q": query, "num": 2},
        timeout=12,
    )
    response.raise_for_status()
    data = response.json()
    return data.get("organic", []) or []


def _extract_price_text(text: str) -> str:
    patterns = [
        r"(৳\s?[\d,]+)",
        r"([\d,]+\s?৳)",
        r"(\bBDT\s?[\d,]+)",
        r"(\bTk\.?\s?[\d,]+)",
        r"(\$[\d,]+(?:\.\d+)?)",
        r"(\bUSD\s?[\d,]+(?:\.\d+)?)",
        r"(€[\d,]+(?:\.\d+)?)",
        r"(\bEUR\s?[\d,]+(?:\.\d+)?)",
        r"(£[\d,]+(?:\.\d+)?)",
        r"(\bGBP\s?[\d,]+(?:\.\d+)?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return ""


def _dedupe_items(items: List[PriceItem]) -> List[PriceItem]:
    seen = set()
    unique = []
    for item in items:
        key = (item.title, item.link)
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique
