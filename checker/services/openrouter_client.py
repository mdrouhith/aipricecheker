import json
import os
import re
from typing import Any, Dict, List

import requests


def summarize_with_openrouter(
    payload: Dict[str, Any],
    products: List[Dict[str, Any]],
    pricing: Dict[str, Any],
) -> Dict[str, Any]:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        return {}

    model = os.getenv("OPENROUTER_MODEL", "anthropic/claude-sonnet-4.6")
    prompt = (
        "You are PriceNinja AI, the smartest price analysis assistant for Bangladesh and global markets. "
        "Always respond in JSON format only. Never add extra text outside JSON. "
        "Never say you cannot help. Always give specific numbers in BDT. "
        "Never give vague answers like 'price varies' or 'depends on market'. "
        "Always respond in the same language as input.language. "
        "Return exactly this JSON schema for FEATURE 1: PRICE CHECK: "
        "{"
        "\"product_name\": \"\","
        "\"product_category\": \"\","
        "\"overprice_score\": 0,"
        "\"verdict\": \"FAIR|SLIGHTLY HIGH|OVERPRICED|VERY OVERPRICED\","
        "\"verdict_bangla\": \"\","
        "\"quoted_price\": 0,"
        "\"fair_price_min\": 0,"
        "\"fair_price_max\": 0,"
        "\"overpaying_amount\": 0,"
        "\"saveable_amount\": 0,"
        "\"ai_explanation\": \"\","
        "\"ai_explanation_bangla\": \"\","
        "\"better_deals\": [{"
        "\"store_name\": \"\","
        "\"price\": 0,"
        "\"currency\": \"BDT\","
        "\"is_official\": true,"
        "\"has_warranty\": true,"
        "\"warranty_duration\": \"\","
        "\"delivery_info\": \"\","
        "\"trust_score\": 0,"
        "\"trust_reason\": \"\","
        "\"affiliate_search_query\": \"\","
        "\"savings_vs_quoted\": 0"
        "}],"
        "\"fake_risk\": {"
        "\"probability\": 0,"
        "\"risk_level\": \"LOW|MEDIUM|HIGH|VERY HIGH\","
        "\"reason\": \"\","
        "\"inspection_checklist\": [\"\", \"\", \"\", \"\", \"\"],"
        "\"walk_away\": false"
        "},"
        "\"grey_market\": {"
        "\"is_grey_market\": false,"
        "\"official_bd_available\": false,"
        "\"risks\": [\"\", \"\", \"\"],"
        "\"import_option_available\": false"
        "},"
        "\"buyer_checklist\": [\"\", \"\", \"\", \"\"],"
        "\"price_trend\": \"RISING|FALLING|STABLE\","
        "\"best_time_to_buy\": \"\","
        "\"similar_products\": [{"
        "\"name\": \"\","
        "\"estimated_price\": 0,"
        "\"tag\": \"Best Value|Upgrade|Alternative\","
        "\"why_consider\": \"\""
        "}]"
        "}"
        "If any field is unknown, estimate using provided results and pricing, but never leave fields empty. "
        "Always prioritize official warranty options and user safety. "
        "Calculate trust_score (0-100) for better_deals based on seller reputation and warranty. "
        "Keep ai_explanation and ai_explanation_bangla within 2 short sentences. "
        "fake_risk.reason must be 1 short sentence. "
        "buyer_checklist and inspection_checklist must be 3 short items."
    )
    user_message = {
        "input": payload,
        "results": products,
        "pricing": pricing,
    }

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(user_message)},
                ],
            },
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        choices = data.get("choices") or []
        message = choices[0].get("message") if choices else None
        content = message.get("content") if isinstance(message, dict) else ""
        if not content:
            return {}
        return _parse_json_output(content)
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return {}


def _parse_json_output(content: str) -> Dict[str, Any]:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        matches = re.findall(r"\{[\s\S]*\}", content)
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue
    return {"raw": content}
