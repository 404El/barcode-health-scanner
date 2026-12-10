NUTRISCORE = {
    "a": "Very good nutritional quality",
    "b": "Good nutritional quality",
    "c": "Average nutritional quality",
    "d": "Poor nutritional quality",
    "e": "Bad nutritional quality",
}

NOVA = {
    1: "Unprocessed or minimally processed",
    2: "Processed culinary ingredient",
    3: "Processed food",
    4: "Ultra-processed food",
}

# (API key, label, unit, (low_max, high_min) per 100 g or None)
# The thresholds are the UK Food Standards Agency "traffic light" values
NUTRIENTS = [
    ("energy-kcal",   "Energy",        "kcal", None),
    ("fat",           "Fat",           "g",    (3.0, 17.5)),
    ("saturated-fat", "Saturated fat", "g",    (1.5, 5.0)),
    ("carbohydrates", "Carbohydrates", "g",    None),
    ("sugars",        "Sugars",        "g",    (5.0, 22.5)),
    ("fiber",         "Fibre",         "g",    None),
    ("proteins",      "Protein",       "g",    None),
    ("salt",          "Salt",          "g",    (0.3, 1.5)),
]


def clean_tag(tag):
    """'en:soybeans' -> 'Soybeans',  'en:e322' -> 'E322'"""
    text = tag.split(":", 1)[-1].replace("-", " ")
    if text[:1] == "e" and text[1:2].isdigit():
        return "E" + text[1:]
    return text[:1].upper() + text[1:]


def to_number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def level(amount, thresholds, api_level=None):
    """Return 'low', 'moderate' or 'high'. Prefer the API's own answer if it has one."""
    if api_level in ("low", "moderate", "high"):
        return api_level
    if amount is None or thresholds is None:
        return ""
    low_max, high_min = thresholds
    if amount <= low_max:
        return "low"
    if amount > high_min:
        return "high"
    return "moderate"


def summarize(product):
    """Turn an Open Food Facts product dict into a clean, simple dict."""
    nutriments = product.get("nutriments", {})
    api_levels = product.get("nutrient_levels", {})

    nutrients = []
    warnings = []
    for key, label, unit, thresholds in NUTRIENTS:
        amount = to_number(nutriments.get(f"{key}_100g"))
        lvl = level(amount, thresholds, api_levels.get(key))
        nutrients.append((label, amount, unit, lvl))
        if lvl == "high":
            warnings.append(f"High in {label.lower()}")

    grade = str(product.get("nutriscore_grade") or "").lower()
    nova = to_number(product.get("nova_group"))
    nova = int(nova) if nova else None
    if nova == 4:
        warnings.append("Ultra-processed")

    return {
        "name": product.get("product_name") or "Unknown product",
        "brand": product.get("brands", ""),
        "quantity": product.get("quantity", ""),
        "nutriscore": grade.upper() if grade in NUTRISCORE else None,
        "nutriscore_text": NUTRISCORE.get(grade, "Not rated"),
        "nova": nova,
        "nova_text": NOVA.get(nova, "Unknown"),
        "nutrients": nutrients,
        "warnings": warnings,
        "allergens": [clean_tag(t) for t in product.get("allergens_tags", [])],
        "additives": [clean_tag(t) for t in product.get("additives_tags", [])],
        "ingredients": product.get("ingredients_text", ""),
    }


if __name__ == "__main__":
    import sys
    from off_client import lookup

    code = sys.argv[1] if len(sys.argv) > 1 else "3017620422003"
    product = lookup(code)
    if product is None:
        print(f"{code} isn't in Open Food Facts.")
        raise SystemExit

    s = summarize(product)
    print(f"\n{s['name']}  ({s['brand']}, {s['quantity']})")
    print(f"Nutri-Score: {s['nutriscore'] or '?'}  - {s['nutriscore_text']}")
    print(f"NOVA:        {s['nova'] or '?'}  - {s['nova_text']}")
    print("\nPer 100 g:")
    for label, amount, unit, lvl in s["nutrients"]:
        amt = f"{amount:g} {unit}" if amount is not None else "-"
        print(f"  {label:<15}{amt:>10}   {lvl}")
    print("\nWarnings: ", ", ".join(s["warnings"]) or "none")
    print("Allergens:", ", ".join(s["allergens"]) or "none listed")
    print("Additives:", ", ".join(s["additives"]) or "none listed")