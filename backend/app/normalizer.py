import re

STREET_TYPES = {
    "st": "Street",
    "street": "Street",
    "rd": "Road",
    "road": "Road",
    "ave": "Avenue",
    "av": "Avenue",
    "avenue": "Avenue",
    "blvd": "Boulevard",
    "boulevard": "Boulevard",
    "dr": "Drive",
    "drive": "Drive",
    "cres": "Crescent",
    "crescent": "Crescent",
    "crt": "Court",
    "ct": "Court",
    "court": "Court",
    "ln": "Lane",
    "lane": "Lane",
    "pl": "Place",
    "place": "Place",
    "way": "Way",
    "pkwy": "Parkway",
}

DIRECTIONS = {
    "n": "North",
    "s": "South",
    "e": "East",
    "w": "West",
    "north": "North",
    "south": "South",
    "east": "East",
    "west": "West",
}

UNIT_PATTERN = re.compile(
    r"(?:\b(?:apartment|apt|unit|suite|ste)\b\.?\s*#?|#)\s*([\w-]+)",
    re.IGNORECASE,
)

FIELDS = ["street_number", "street_name", "unit"]


def format_address(components: dict) -> str:
    """Combine available street components into one address."""

    street = " ".join(
        filter(
            None,
            [
                components.get("street_number"),
                components.get("street_name"),
            ],
        )
    )

    parts = [street] if street else []

    if components.get("unit"):
        parts.append(f"Unit {components['unit']}")

    return ", ".join(parts)


def normalize(raw: str) -> dict:
    """Normalize an address without inventing missing information."""

    components = {field: None for field in FIELDS}

    # Clean up extra spaces.
    text = " ".join(raw.split())

    # Extract apartment or unit information.
    unit_match = UNIT_PATTERN.search(text)

    if unit_match:
        components["unit"] = unit_match.group(1).upper()
        text = text[:unit_match.start()] + "," + text[unit_match.end():]

    text = text.replace(".", "").strip(" ,")

    # Extract the street number.
    number_match = re.match(r"(?:(\w+)-)?(\d+[a-z]?)\b", text, re.IGNORECASE)

    if number_match:
        if number_match.group(1):
            components["unit"] = components["unit"] or number_match.group(1).upper()

        components["street_number"] = number_match.group(2).upper()
        text = text[number_match.end():].strip(" ,")

    # Identify the street name and type.
    first_part = text.split(",")[0]
    words = first_part.split()

    street_end = len(words)

    for index, word in enumerate(words):
        if index > 0 and word.lower() in STREET_TYPES:
            street_end = index + 1

            # Include a direction after the street type.
            if street_end < len(words):
                if words[street_end].lower() in DIRECTIONS:
                    street_end += 1

            break

    street_words = words[:street_end]

    normalized_words = []

    for index, word in enumerate(street_words):
        lower_word = word.lower()

        if index > 0 and lower_word in STREET_TYPES:
            normalized_words.append(STREET_TYPES[lower_word])

        elif lower_word in DIRECTIONS:
            normalized_words.append(DIRECTIONS[lower_word])

        else:
            normalized_words.append(word.capitalize())

    components["street_name"] = " ".join(normalized_words) or None

    # Identify information that could not be included.
    extra_words = words[street_end:]
    remaining_text = text.split(",", 1)

    if len(remaining_text) > 1:
        extra_words.extend(remaining_text[1].replace(",", " ").split())

    warnings = []

    if not components["street_number"]:
        warnings.append("Missing street number")

    if not components["street_name"]:
        warnings.append("Missing street name")

    if components["street_name"]:
        has_street_type = any(
            word in STREET_TYPES.values()
            for word in components["street_name"].split()
        )

        if not has_street_type:
            warnings.append("Missing street type")

    if extra_words:
        warnings.append(
            "Ignored text that is not part of the street: "
            + " ".join(extra_words)
        )

    return {
        **components,
        "formatted_address": format_address(components),
        "warnings": warnings,
    }