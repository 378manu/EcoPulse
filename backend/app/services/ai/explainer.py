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
from backend.app.services.recommendations import evaluate_recommendations

logger = logging.getLogger(__name__)

REQUIRED_ENDING = "This explanation is generated from EcoPulse data. It is not medical advice."


class GeminiCallError(RuntimeError):
    """Categorized Gemini API failure that never exposes secret credentials."""

    def __init__(self, category: str, detail: str):
        self.category = category
        self.detail = detail
        super().__init__(f"{category}: {detail}")

SYSTEM_PROMPT = (
    "You are EcoPulse's plain-language environmental conditions and guidance formatter.\n"
    "OUTPUT FORMAT (return ONLY a valid JSON object matching this exact schema):\n"
    "{\n"
    '  "environmental_summary": [\n'
    '    {"statement": "Short conversational sentence about present conditions.", "evidence": "Metric: value unit"}\n'
    "  ],\n"
    '  "recommendations": [\n'
    '    {"statement": "Short practical recommendation grounded in supplied data.", "evidence": "Supporting Metric: value unit"}\n'
    "  ]\n"
    "}\n"
    "REQUIREMENTS:\n"
    "- environmental_summary: 3 to 6 short, conversational statements covering air quality, weather/temperature/heat, UV, rainfall/wind, and overall CSI where available.\n"
    "- recommendations: 2 to 5 practical, non-redundant recommendations grounded in authoritative_recommendations and supplied values.\n"
    "- EVIDENCE IN BRACKETS: Every statement MUST have concise factual evidence containing actual supplied numerical value(s) with units (e.g. 'Temperature: 27.8 °C, Heat Risk: 0', 'UV Index: 3.7', 'Rainfall: 0 mm', 'O3: 102 µg/m³'). If an expected metric is unavailable, omit that metric or state 'Data unavailable'.\n"
    "- AQI VS POLLUTANTS: ONLY include 'AQI: <value>' if a real numeric 'aqi' field is provided in the JSON input. NEVER invent AQI or convert PM2.5/PM10/O3 into AQI. If AQI is null or absent, describe the pollutant/Air Risk status using pollutant concentrations (e.g. 'PM2.5: 13 µg/m³') and/or 'Air Risk: <score>'.\n"
    "- CONSISTENCY & HONESTY: Never claim air quality is 'good' if Air Risk >= 50 or pollutants are elevated. Never describe heat as 'high' when Heat Risk is 0. Never confuse computer-modelled estimates with physical ground sensors. Never give medical diagnoses or claim a pollutant caused a health condition.\n"
    "- NUMBERS: Use ONLY numbers explicitly present as JSON number fields in the supplied environmental measurements and risk scores. Do NOT mention averaging windows (such as 24-hour standards) or formula weights (such as 0.5). Preserve original units, except omit 'dimensionless' for UV Index (write 'UV Index: <value>')."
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


def _has_real_aqi(structured_data: Dict[str, Any]) -> bool:
    """Return True only when a non-null numeric AQI value is explicitly present."""
    top_aqi = structured_data.get("aqi")
    if isinstance(top_aqi, (int, float)) and not isinstance(top_aqi, bool):
        return True
    aq_map = structured_data.get("air_quality") or {}
    if isinstance(aq_map, dict):
        aqi_entry = aq_map.get("aqi")
        if isinstance(aqi_entry, dict):
            val = aqi_entry.get("value")
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                return True
        elif isinstance(aqi_entry, (int, float)) and not isinstance(aqi_entry, bool):
            return True
    return False


def _metric_numeric_value(entry: Any) -> Optional[float]:
    if isinstance(entry, dict):
        if entry.get("status") == "unavailable":
            return None
        val = entry.get("value")
    else:
        val = entry
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
    except (TypeError, ValueError):
        return None
    return num if num == num and num not in (float("inf"), float("-inf")) else None


def _build_authoritative_recommendations(structured_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build sanitized authoritative recommendations for LLM grounding (no threshold numbers)."""
    raw_recs = structured_data.get("recommendations")
    if not isinstance(raw_recs, list) or not raw_recs:
        metrics: Dict[str, Optional[float]] = {}
        for section in ("weather", "air_quality"):
            sec_map = structured_data.get(section) or {}
            if isinstance(sec_map, dict):
                for k, v in sec_map.items():
                    metrics[k] = _metric_numeric_value(v)
        air_score = (structured_data.get("air_pollution_risk") or {}).get("overall_score")
        heat_score = (structured_data.get("heat_stress_risk") or {}).get("overall_score")
        csi_score = (structured_data.get("compound_stress") or {}).get("csi")
        evaluated = evaluate_recommendations(
            metrics=metrics,
            air_risk_score=air_score,
            heat_risk_score=heat_score,
            csi_score=csi_score,
        )
        raw_recs = evaluated.get("recommendations") or []

    return [
        {
            "rule_id": rec.get("rule_id"),
            "priority": rec.get("priority"),
            "title": rec.get("title"),
            "action": rec.get("action"),
            "evidence": rec.get("evidence"),
        }
        for rec in raw_recs
        if isinstance(rec, dict)
    ]


def _parse_structured_bullets(raw_text: str) -> Optional[Tuple[List[Dict[str, str]], List[Dict[str, str]]]]:
    """Parse structured JSON summary + recommendations from Gemini output."""
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE | re.DOTALL).strip()
    if not text.startswith("{"):
        return None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    raw_summary = parsed.get("environmental_summary")
    raw_recs = parsed.get("recommendations")
    if not isinstance(raw_summary, list) or not isinstance(raw_recs, list):
        return None

    def normalize_items(items: List[Any]) -> List[Dict[str, str]]:
        out: List[Dict[str, str]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            stmt = str(item.get("statement") or "").strip()
            ev = str(item.get("evidence") or "").strip()
            if ev.startswith("(") and ev.endswith(")"):
                ev = ev[1:-1].strip()
            if not stmt or not ev:
                continue
            out.append({
                "statement": stmt,
                "evidence": ev,
                "formatted": f"{stmt} ({ev})",
            })
        return out

    return normalize_items(raw_summary), normalize_items(raw_recs)


def _format_structured_explanation(
    summary_items: List[Dict[str, str]],
    rec_items: List[Dict[str, str]],
) -> str:
    """Format validated bullets into the canonical EcoPulse Markdown display."""
    lines = ["**Environmental Summary**", ""]
    for item in summary_items:
        lines.append(f"- {item['formatted']}")
    lines.extend(["", "**Recommendations**", ""])
    for item in rec_items:
        lines.append(f"- {item['formatted']}")
    lines.extend(["", REQUIRED_ENDING])
    return "\n".join(lines)


def validate_explanation(text: str, structured_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """Validate LLM output against EcoPulse data integrity and safety rules.

    Rejects:
    - Empty output
    - Missing required disclaimer ending
    - Medical diagnosis/prediction phrasing
    - Fabricated AQI when no actual AQI value was supplied
    - Contradictory high-heat / good-air claims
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

    if not _has_real_aqi(structured_data):
        if re.search(r"\baqi\b\s*(?::|=|is|score|of)?\s*-?\d", lower_text) or "aqi:" in lower_text:
            return False, "AQI value referenced when no actual AQI was supplied"

    air_score = _metric_numeric_value((structured_data.get("air_pollution_risk") or {}).get("overall_score"))
    if air_score is not None and air_score >= 50.0:
        if re.search(r"\bair quality is good\b|\bgood air quality\b", lower_text):
            return False, "Contradictory claim: air quality described as good while Air Risk >= 50"

    heat_score = _metric_numeric_value((structured_data.get("heat_stress_risk") or {}).get("overall_score"))
    if heat_score is not None and heat_score == 0.0:
        if re.search(r"\bheat (?:is|conditions are) high\b|\bhigh heat\b|\bextreme heat\b", lower_text):
            return False, "Contradictory claim: heat described as high while Heat Risk is 0"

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
                            "Generate a structured Environmental Summary and Recommendations JSON "
                            "strictly grounded in these supplied measurements, scores, and "
                            "authoritative_recommendations:\n\n"
                            + json.dumps(structured_data, indent=2, default=str)
                        )
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 900,
            "responseMimeType": "application/json",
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

    validation_data = {k: v for k, v in structured_data.items() if k != "recommendations"}
    prompt_data = dict(validation_data)
    prompt_data["authoritative_recommendations"] = _build_authoritative_recommendations(structured_data)

    if not api_key and llm_caller is None:
        return {
            "ai_available": False,
            "explanation": None,
            "environmental_summary": [],
            "recommendations": [],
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
        raw_text = await caller(api_key or "", model, prompt_data)
    except GeminiCallError as exc:
        logger.warning("AI explanation generation failed (%s): %s", exc.category, exc.detail)
        return {
            "ai_available": False,
            "explanation": None,
            "environmental_summary": [],
            "recommendations": [],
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
            "environmental_summary": [],
            "recommendations": [],
            "message": "Explanation unavailable: service error. Please review the structured data below.",
            "error_category": "service error",
            "validation_passed": False,
            "rejected_reason": "service error",
            "model": model,
            "structured_data": structured_data,
            "disclaimer": REQUIRED_ENDING,
        }

    structured_bullets = _parse_structured_bullets(raw_text)
    if structured_bullets is not None:
        summary_items, rec_items = structured_bullets
        if not summary_items or not rec_items:
            reason = "Structured response missing required environmental_summary or recommendations items"
            logger.warning("Rejected LLM explanation during validation: %s", reason)
            return {
                "ai_available": False,
                "explanation": None,
                "environmental_summary": [],
                "recommendations": [],
                "message": "Explanation unavailable: validation error (LLM output rejected). Please review the structured data below.",
                "error_category": "validation error",
                "validation_passed": False,
                "rejected_reason": reason,
                "model": model,
                "structured_data": structured_data,
                "disclaimer": REQUIRED_ENDING,
            }
        for item in summary_items + rec_items:
            ev_lower = item["evidence"].lower()
            has_number = bool(_NUMBER_RE.search(item["evidence"]))
            has_unavailable = "unavailable" in ev_lower or "not available" in ev_lower
            if not (has_number or has_unavailable):
                reason = f"Statement missing numerical evidence: {item['formatted']!r}"
                logger.warning("Rejected LLM explanation during validation: %s", reason)
                return {
                    "ai_available": False,
                    "explanation": None,
                    "environmental_summary": [],
                    "recommendations": [],
                    "message": "Explanation unavailable: validation error (LLM output rejected). Please review the structured data below.",
                    "error_category": "validation error",
                    "validation_passed": False,
                    "rejected_reason": reason,
                    "model": model,
                    "structured_data": structured_data,
                    "disclaimer": REQUIRED_ENDING,
                }
        formatted_text = _format_structured_explanation(summary_items, rec_items)
    else:
        summary_items = []
        rec_items = []
        formatted_text = raw_text.strip()

    ok, reason = validate_explanation(formatted_text, validation_data)
    if not ok:
        logger.warning("Rejected LLM explanation during validation: %s", reason)
        return {
            "ai_available": False,
            "explanation": None,
            "environmental_summary": [],
            "recommendations": [],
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
        "explanation": formatted_text,
        "environmental_summary": summary_items,
        "recommendations": rec_items,
        "message": "Validated plain-language explanation generated from backend data.",
        "error_category": None,
        "validation_passed": True,
        "rejected_reason": None,
        "model": model,
        "structured_data": structured_data,
        "disclaimer": REQUIRED_ENDING,
    }
