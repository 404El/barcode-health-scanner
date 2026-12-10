#  Barcode Health Scanner

A desktop app that scans food barcodes with your computer's webcam and instantly shows what the product is and how healthy it is: Nutri-Score, processing level, nutrition traffic lights, allergens, additives, and ingredients.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8%2B-5C3EE8?logo=opencv&logoColor=white)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-informational)
![Open Food Facts](https://img.shields.io/badge/Data-Open%20Food%20Facts-orange)

![App screenshot](docs/screenshot.png)

---

## Features

- **Live barcode scanning**: point any webcam at an EAN-13, EAN-8, UPC-A or UPC-E barcode
- **Product lookup**: name, brand, quantity and ingredients from [Open Food Facts](https://world.openfoodfacts.org)
- **Health scores at a glance**
  - **Nutri-Score** (A–E): overall nutritional quality
  - **NOVA group** (1–4): how processed the food is
- **Nutrition traffic lights**: fat, saturated fat, sugars and salt per 100 g, rated low / moderate / high
- **Warnings**: flags products that are high in fat, sugar or salt, or are ultra-processed
- **Allergens & additives**: listed in plain English (e.g. `Milk`, `E322`)
- **Manual entry**: type a barcode when the camera can't read it
- **Responsive UI**: lookups run on a background thread so the video never freezes
- **Session cache**: re-scanning an item is instant

## How it works

```
 Webcam ──► OpenCV ──► pyzbar ──► barcode number
                                        │
                                        ▼
                         Open Food Facts API (JSON)
                                        │
                                        ▼
                    health.py ──► clean health summary
                                        │
                                        ▼
                               Tkinter window
```

1. **OpenCV** captures frames from the webcam.
2. **pyzbar** (ZBar) finds and decodes barcodes in each frame.
3. The barcode is sent to the **Open Food Facts API** on a background thread.
4. **`health.py`** turns the raw JSON into scores, nutrient levels and warnings.
5. The **Tkinter** UI displays the results next to the live video.

## Tech stack

| Part | Tool |
|---|---|
| Language | Python 3 |
| Camera & image processing | OpenCV |
| Barcode decoding | pyzbar (ZBar) |
| GUI | Tkinter + Pillow |
| Product data | Open Food Facts REST API (no API key needed) |
| HTTP | Python standard library (`urllib`) |

## Getting started

### Prerequisites

- Python 3.10 or newer
- A webcam
- An internet connection (for product lookups)

### Installation

```bash
git clone https://github.com/404El/barcode-health-scanner.git
cd barcode-health-scanner
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

pyzbar needs the ZBar library:

| OS | What to do |
|---|---|
| **Windows** | ZBar is included, but it needs the Visual C++ 2013 runtime: `winget install --id Microsoft.VCRedist.2013.x64 -e` |
| **macOS** | `brew install zbar` |
| **Linux** | `sudo apt install libzbar0` |

### Run it

```bash
python app.py
```

Hold a product's barcode 15–25 cm (6–10 in) from the camera in good light. You'll hear a beep when it's read, and the product details appear on the right.

Each module can also be run on its own for testing:

```bash
python scanner.py                  # camera + barcode detection only
python off_client.py 3017620422003 # look up a barcode, print raw fields
python health.py 3017620422003     # look up a barcode, print the health summary
```

## Project structure

```
barcode-health-scanner/
├── app.py            # Tkinter GUI: video feed, threading, display
├── scanner.py        # Finds and decodes barcodes in camera frames
├── off_client.py     # Open Food Facts API client
├── health.py         # Turns raw product data into a health summary
├── requirements.txt
└── README.md
```

## Understanding the scores

**Nutri-Score** rates overall nutritional quality from **A** (best) to **E** (worst), based on calories, sugar, saturated fat, salt, fibre, protein and fruit/vegetable content.

**NOVA** classifies foods by how processed they are:

| Group | Meaning |
|---|---|
| 1 | Unprocessed or minimally processed (fruit, milk, eggs) |
| 2 | Processed culinary ingredients (oil, butter, sugar) |
| 3 | Processed foods (cheese, canned vegetables, fresh bread) |
| 4 | Ultra-processed foods (soft drinks, packaged snacks, instant noodles) |

**Traffic lights** use the UK Food Standards Agency thresholds per 100 g:

| Nutrient | 🟢 Low | 🟡 Moderate | 🔴 High |
|---|---|---|---|
| Fat | ≤ 3 g | 3–17.5 g | > 17.5 g |
| Saturated fat | ≤ 1.5 g | 1.5–5 g | > 5 g |
| Sugars | ≤ 5 g | 5–22.5 g | > 22.5 g |
| Salt | ≤ 0.3 g | 0.3–1.5 g | > 1.5 g |

## Troubleshooting

| Problem | Fix |
|---|---|
| `Could not find module 'libzbar-64.dll'` (Windows) | Install the Visual C++ 2013 runtime (see Installation). |
| `Couldn't open camera` | Close other apps using the camera (Teams, Zoom), or change `VideoCapture(0, ...)` to `1`. |
| Black video on Windows | Settings → Privacy & security → Camera → turn on **Let desktop apps access your camera**. |
| Barcode isn't detected | Use better lighting, avoid glare, move the item a bit further away so the camera can focus. |
| "isn't in Open Food Facts yet" | The database is crowd-sourced. You can add the product at [world.openfoodfacts.org](https://world.openfoodfacts.org). |

## Roadmap

- [ ] Show the product's photo
- [ ] Validate barcode check digits to filter out misreads
- [ ] Scan history with export to CSV
- [ ] Personal allergen alerts (e.g. highlight anything containing peanuts)
- [ ] Compare two products side by side
- [ ] Package as a standalone `.exe` with PyInstaller

## Acknowledgements

- Product data from [Open Food Facts](https://world.openfoodfacts.org), the free, open, crowd-sourced food database, licensed under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/)
- Barcode decoding by [ZBar](https://github.com/mchehab/zbar) via [pyzbar](https://github.com/NaturalHistoryMuseum/pyzbar)

## Disclaimer

This app is for informational purposes only. Product data is crowd-sourced and may be incomplete or out of date. Always check the package label, especially for allergens.

---

Made by [Eleni Mekonnen](https://github.com/404El)
