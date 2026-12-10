import json
import sys
import urllib.error
import urllib.request

API = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
# Open Food Facts asks every app to identify itself
HEADERS = {"User-Agent": "BarcodeHealthScanner/1.0 (student project)"}


def fetch_product(code):
    """Return the product as a dict, or None if the barcode isn't in the database."""
    request = urllib.request.Request(API.format(code=code), headers=HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 404:          # 404 = they don't have this product
            return None
        raise
    if data.get("status") != 1:
        return None
    return data["product"]


def lookup(code):
    """US barcodes are sometimes stored with or without a leading 0, so try both."""
    candidates = [code]
    if len(code) == 12:
        candidates.append("0" + code)
    elif len(code) == 13 and code.startswith("0"):
        candidates.append(code[1:])
    for c in candidates:
        product = fetch_product(c)
        if product:
            return product
    return None


if __name__ == "__main__":
    # Use the barcode you type after the file name, or a default test product
    code = sys.argv[1] if len(sys.argv) > 1 else "3017620422003"
    product = lookup(code)
    if product is None:
        print(f"{code} isn't in Open Food Facts.")
    else:
        print("Name:      ", product.get("product_name"))
        print("Brand:     ", product.get("brands"))
        print("Nutri-Score:", product.get("nutriscore_grade"))
        print("NOVA group:", product.get("nova_group"))
        print("Allergens: ", product.get("allergens_tags"))
        print("Sugar/100g:", product.get("nutriments", {}).get("sugars_100g"))