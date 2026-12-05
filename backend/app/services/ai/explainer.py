"""AI Environmental Risk Analysis — Explanation Layer (Feature 5).

Calls the Gemini API strictly from the backend with structured risk data only.
Never stores API keys in code (reads GEMINI_API_KEY from config/environment).
Validates every LLM response to reject any hallucinated numbers or missing
medical-advice disclaimers. If the LLM is unavailable or fails validation,
returns the structured input data with an explicit unavailable message.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional, Set, Tuple

import httpx

from backend.config import settings

logger = logging.getLogger(__name__)

REQUIRED_ENDING = "This explanation is generated from EcoPulse data. It is not medical advice."


class GeminiCallError(RuntimeError):
    """Categorized Gemini API failure that never exposes secret credentials."""

    def __init__(self, category: str, detail: str):
        self.category = category
        self.detail = detail
        super().__init__(f"{category}: {detail}")

SYSTEM_PROMPT = (
    "You are EcoPulse's plain-language environmental conditions explainer.\n"
    "YOUR ROLE:\n"
    "- Translate ALL the current numbers and scores (weather, air quality pollutants, Air Risk, Heat Risk, and CSI) into clear, easy-to-read everyday language describing present conditions.\n"
    "- Organize smoothly into 3 short paragraphs: (1) Current Weather, (2) Air Quality Readings, (3) Overall Risk & Stress Summary.\n"
    "- Mention each pollutant simply in plain words (for example: fine dust PM2.5, coarser dust PM10, nitrogen dioxide NO2, carbon monoxide CO, ozone O3, and sulfur dioxide SO2) and explain what the scores mean for current conditions.\n"
    "- Do NOT give recommendations, action steps, precautions, or medical advice. Only describe present conditions.\n"
    "- Do NOT add filler sentences like 'there are no missing values' or long lectures about street sensors vs computer models. Simply refer briefly to air quality readings as 'model-based', and only mention missing data if a specific value is actually missing.\n"
    "STRICT INTEGRITY RULES:\n"
    "1. Every number you write MUST match a numeric value explicitly provided in the JSON input fields (never round differently, invent, or calculate new numbers).\n"
    "2. Do NOT mention averaging periods (such as 24-hour standards), formula weights (such as 0.5), or numbered lists.\n"
    "3. Do NOT diagnose conditions or predict personal health outcomes.\n"
    f"4. End with this exact sentence on its own line:\n{REQUIRED_ENDING}"
)

# Tokens containing digits that are chemical/domain identifiers, not data numbers
_IDENTIFIER_PATTERNS = [
    re.compile(r"\bPM\s*2\.5\b", re.IGNORECASE),
    re.compile(r"\bPM\s*10\b", re.IGNORECASE),
    re.compile(r"\bNO\s*2\b", re.IGNORECASE),
    re.compile(r"\bSO\s*2\b", re.IGNORECASE),
    re.compile(r"\bO\s*3\b", re.IGNORECASE),
    re.compile(r"\bCO\s*2\b", re.IGNORECASE),
    re.compile(r"\bH\s*3\b", re.IGNORECASE),
    re.compile(r"\bEcoPulse\s*2\.0\b", re.IGNORECASE),
]

_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])-?\d+(?:\.\d+)?(?![A-Za-z0-9_])")

_FORBIDDEN_MEDICAL_TERMS = (
    "diagnose",
    "diagnosis",
    "prescription",
    "prescribe",
    "you will get",
    "you have asthma",
    "heart attack",
)


def _collect_numbers_and_strings(obj: Any, numbers: Set[float], strings: Set[str]) -> None:
    """Recursively collect numeric values and exact identifier/timestamp strings."""
    if obj is None or isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        val = float(obj)
        if val == val and val not in (float("inf"), float("-inf")):
            numbers.add(val)
        return
    if isinstance(obj, str):
        s = obj.strip()
        if s:
            strings.add(s)
        return
    if isinstance(obj, dict):
        for v in obj.values():
            _collect_numbers_and_strings(v, numbers, strings)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _collect_numbers_and_strings(item, numbers, strings)


def extract_allowed_numbers(structured_data: Dict[str, Any]) -> Set[float]:
    """Return all numeric values present in the structured backend payload."""
    nums: Set[float] = set()
    strs: Set[str] = set()
    _collect_numbers_and_strings(structured_data, nums, strs)
    return nums


def _strip_known_tokens(text: str, structured_data: Dict[str, Any]) -> str:
    """Remove chemical formulas and exact input strings (timestamps, version, H3)
    before scanning for numeric values."""
    cleaned = text
    nums: Set[float] = set()
    strs: Set[str] = set()
    _collect_numbers_and_strings(structured_data, nums, strs)

    # Strip exact non-numeric identifier strings from input (e.g. timestamps, h3_index, methodology_version)
    for s in sorted(strs, key=len, reverse=True):
        if len(s) >= 4 and any(ch.isdigit() for ch in s):
            cleaned = cleaned.replace(s, " ")
            # Also strip date/time prefix like YYYY-MM-DD or HH:MM if timestamp was formatted
            if "T" in s:
                date_part, rest = s.split("T", 1)
                cleaned = cleaned.replace(date_part, " ")
                time_hhmm = rest[:5]
                if ":" in time_hhmm:
                    cleaned = cleaned.replace(time_hhmm, " ")

    for pat in _IDENTIFIER_PATTERNS:
        cleaned = pat.sub(" ", cleaned)

    return cleaned


def validate_explanation(text: str, structured_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate LLM output against EcoPulse data integrity and safety rules.

    Rejects:
    - Empty output
    - Missing required disclaimer ending
    - Medical diagnosis/prediction phrasing
    - Any number not present in ``structured_data``
    """
    if not text or not text.strip():
        return False, "Empty LLM response"

    stripped = text.strip()
    if not stripped.endswith(REQUIRED_ENDING):
        return False, f"Response must end with exact disclaimer: {REQUIRED_ENDING!r}"

    lower_text = stripped.lower()
    for term in _FORBIDDEN_MEDICAL_TERMS:
        if term in lower_text:
            return False, f"Disallowed medical phrasing detected: {term!r}"

    allowed_numbers = extract_allowed_numbers(structured_data)
    cleaned = _strip_known_tokens(stripped, structured_data)
    found_tokens = _NUMBER_RE.findall(cleaned)

    bad_numbers: List[str] = []
    for tok in found_tokens:
        try:
            val = float(tok)
        except ValueError:
            continue
        if not any(abs(val - allowed) <= 1e-6 for allowed in allowed_numbers):
            bad_numbers.append(tok)

    if bad_numbers:
        return (
            False,
            f"Response contained numbers not present in input data: {', '.join(bad_numbers)}",
        )

    return True, None


async def _call_gemini(
    api_key: str,
    model: str,
    structured_data: Dict[str, Any],
    timeout: float = 20.0,
) -> str:
    """Call Gemini generateContent REST API with structured data only."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Explain the following EcoPulse structured environmental data "
                            "in plain language while obeying all system rules:\n\n"
                            + json.dumps(structured_data, indent=2, default=str)
                        )
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 800,
        },
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                url,
                params={"key": api_key},
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise GeminiCallError(
            "network error",
            "Request to Gemini API timed out",
        ) from exc
    except httpx.RequestError as exc:
        raise GeminiCallError(
            "network error",
            "Unable to connect to Gemini API",
        ) from exc

    if resp.status_code >= 400:
        err_msg = ""
        try:
            err_msg = str((resp.json().get("error") or {}).get("message") or "").lower()
        except Exception:
            err_msg = ""

        if resp.status_code in (401, 403) or (
            resp.status_code == 400 and ("api key" in err_msg or "api_key" in err_msg)
        ):
            raise GeminiCallError(
                "auth error",
                f"Gemini authentication rejected (HTTP {resp.status_code})",
            )
        if resp.status_code == 429 or "quota" in err_msg or "rate limit" in err_msg:
            raise GeminiCallError(
                "quota error",
                f"Gemini quota or rate limit exceeded (HTTP {resp.status_code})",
            )
        if resp.status_code == 404:
            raise GeminiCallError(
                "model error",
                f"Gemini model '{model}' unavailable (HTTP 404)",
            )
        if resp.status_code >= 500:
            raise GeminiCallError(
                "service error",
                f"Gemini upstream service error (HTTP {resp.status_code})",
            )
        raise GeminiCallError(
            "request error",
            f"Gemini request failed (HTTP {resp.status_code})",
        )

    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        raise GeminiCallError("empty response", "Gemini API returned no candidates")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(str(p.get("text", "")) for p in parts if not p.get("thought")).strip()
    if not text:
        raise GeminiCallError("empty response", "Gemini API returned empty text")
    return text


async def explain_environmental_risk(
    structured_data: Dict[str, Any],
    *,
    llm_caller=None,
) -> Dict[str, Any]:
    """Generate and validate a plain-language explanation for structured risk data."""
    api_key = (settings.gemini_api_key or os.environ.get("GEMINI_API_KEY") or "").strip() or None
    model = settings.gemini_model or os.environ.get("GEMINI_MODEL") or "gemini-3.5-flash-lite"

    if not api_key and llm_caller is None:
        return {
            "ai_available": False,
            "explanation": None,
            "message": "Explanation unavailable: GEMINI_API_KEY not configured. Structured data is provided below.",
            "error_category": "API key not configured",
            "validation_passed": False,
            "rejected_reason": "API key not configured",
            "model": model,
            "structured_data": structured_data,
            "disclaimer": REQUIRED_ENDING,
        }

    try:
        caller = llm_caller or _call_gemini
        raw_text = await caller(api_key or "", model, structured_data)
    except GeminiCallError as exc:
        logger.warning("AI explanation generation failed (%s): %s", exc.category, exc.detail)
        return {
            "ai_available": False,
            "explanation": None,
            "message": f"Explanation unavailable: {exc.category}. {exc.detail}. Structured data is provided below.",
            "error_category": exc.category,
            "validation_passed": False,
            "rejected_reason": exc.category,
            "model": model,
            "structured_data": structured_data,
            "disclaimer": REQUIRED_ENDING,
        }
    except Exception:
        logger.warning("AI explanation generation failed (service error)")
        return {
            "ai_available": False,
            "explanation": None,
            "message": "Explanation unavailable: service error. Please review the structured data below.",
            "error_category": "service error",
            "validation_passed": False,
            "rejected_reason": "service error",
            "model": model,
            "structured_data": structured_data,
            "disclaimer": REQUIRED_ENDING,
        }

    ok, reason = validate_explanation(raw_text, structured_data)
    if not ok:
        logger.warning("Rejected LLM explanation during validation: %s", reason)
        return {
            "ai_available": False,
            "explanation": None,
            "message": "Explanation unavailable: validation error (LLM output rejected). Please review the structured data below.",
            "error_category": "validation error",
            "validation_passed": False,
            "rejected_reason": reason,
            "model": model,
            "structured_data": structured_data,
            "disclaimer": REQUIRED_ENDING,
        }

    return {
        "ai_available": True,
        "explanation": raw_text.strip(),
        "message": "Validated plain-language explanation generated from backend data.",
        "error_category": None,
        "validation_passed": True,
        "rejected_reason": None,
        "model": model,
        "structured_data": structured_data,
        "disclaimer": REQUIRED_ENDING,
    }
