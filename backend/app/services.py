import json
import os
import re
import threading
import time

import httpx
from pydantic import BaseModel, ConfigDict

from .normalizer import FIELDS, format_address, normalize


# AI response structure
class AIAddress(BaseModel):
    model_config = ConfigDict(extra="forbid")

    street_number: str | None
    street_name: str | None
    unit: str | None


# Geocoding cache and request controls
GEOCODING_URL = "https://nominatim.openstreetmap.org/search"

_geocoding_lock = threading.Lock()
_geocoding_cache = {}
_last_request_time = 0.0


def clean_key(value: str) -> str:
    """Remove punctuation and spaces for comparing address components."""

    return re.sub(r"\W", "", value).lower()


def ai_normalize(raw: str) -> dict:
    """Normalize an address using Ollama.

    Raises an exception if the AI request or validation fails.
    The caller is responsible for falling back to rule-based normalization.
    """

    original = normalize(raw)

    ollama_url = os.getenv(
        "OLLAMA_URL",
        "http://localhost:11434"
    )

    model = os.getenv(
        "OLLAMA_MODEL",
        "llama3.2:3b"
    )

    prompt = (
        "Split this street address into JSON fields. "
        "Expand abbreviations and fix capitalization. "
        "Use null for anything not present. Never guess.\n"
        f"Address: {json.dumps(raw)}"
    )

    response = httpx.post(
        f"{ollama_url}/api/generate",
        timeout=20,
        json={
            "model": model,
            "stream": False,
            "format": AIAddress.model_json_schema(),
            "options": {"temperature": 0},
            "prompt": prompt,
        },
    )

    response.raise_for_status()

    result = AIAddress.model_validate_json(
        response.json()["response"]
    ).model_dump()

    # Check that the AI did not invent address information.
    original_text = clean_key(raw)

    evidence = original_text + " " + " ".join(
        clean_key(original[field])
        for field in FIELDS
        if original[field]
    )

    for field, value in result.items():
        if value and clean_key(value) not in evidence:
            raise ValueError(f"AI added unsupported {field}")

    # Check that the AI did not remove existing components.
    for field in FIELDS:
        if original[field] and not result[field]:
            raise ValueError(f"AI removed existing {field}")

    return {
        **result,
        "formatted_address": format_address(result),
        "warnings": original["warnings"],
    }


def geocode(address: str) -> dict:
    """Look up an address using OpenStreetMap Nominatim.

    Requests are cached and limited to one per second.
    """

    global _last_request_time

    with _geocoding_lock:

        # Return cached results when available.
        if address in _geocoding_cache:
            return _geocoding_cache[address]

        # Respect Nominatim's request limit.
        elapsed = time.monotonic() - _last_request_time
        wait_time = max(0, 1 - elapsed)

        if wait_time:
            time.sleep(wait_time)

        try:
            response = httpx.get(
                GEOCODING_URL,
                timeout=10,
                params={
                    "q": address,
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "limit": 3,
                    "countrycodes": "ca",
                },
                headers={
                    "User-Agent": os.getenv(
                        "GEOCODER_USER_AGENT",
                        "AddressCleaner/0.1",
                    )
                },
            )

            response.raise_for_status()
            results = response.json()

        except (httpx.HTTPError, ValueError):
            return {"status": "provider_unavailable"}

        finally:
            _last_request_time = time.monotonic()

        if not results:
            result = {"status": "not_found"}

        else:
            best_match = results[0]

            if len(results) > 1:
                status = "ambiguous"
            elif best_match.get("address", {}).get("house_number"):
                status = "matched"
            else:
                status = "partial_match"

            result = {
                "status": status,
                "display_name": best_match["display_name"],
                "latitude": float(best_match["lat"]),
                "longitude": float(best_match["lon"]),
            }

        _geocoding_cache[address] = result

        return result


def confidence(parsed: dict, geo: dict) -> float:
    """Calculate an address completeness and geocoding score."""

    weights = {
        "street_number": 35,
        "street_name": 40,
    }

    score = sum(
        weight
        for field, weight in weights.items()
        if parsed[field]
    )

    geocoding_scores = {
        "matched": 25,
        "partial_match": 10,
        "ambiguous": 5,
    }

    score += geocoding_scores.get(geo["status"], 0)

    return score / 100


def process(raw: str, method: str, city: str | None = None) -> dict:
    """Process an address using AI or rule-based normalization."""

    started = time.perf_counter()

    used_method = "rules"
    warning = None

    # Try AI normalization when requested.
    if method == "ai":
        try:
            parsed = ai_normalize(raw)
            used_method = "ai"

        except (httpx.HTTPError, ValueError, KeyError) as error:
            parsed = normalize(raw)

            warning = (
                f"AI unavailable or rejected "
                f"({type(error).__name__}); used rules"
            )

    else:
        parsed = normalize(raw)

    if warning:
        parsed["warnings"].append(warning)

    # Geocode only when a city and street name are available.
    geocoding = {"status": "not_checked"}

    if city and parsed["street_name"]:
        street_address = format_address({
            **parsed,
            "unit": None,
        })

        geocoding = geocode(f"{street_address}, {city}")

    duration = round(
        (time.perf_counter() - started) * 1000
    )

    return {
        "original_address": raw,
        "normalized": parsed,
        "geocoding": geocoding,
        "method": used_method,
        "confidence": confidence(parsed, geocoding),
        "duration_ms": duration,
    }