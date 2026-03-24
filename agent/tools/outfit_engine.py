"""
OutfitEngineTool
----------------
Returns 4-5 randomised outfit recommendations per request.
No ML, no Pinecone — works immediately with zero dependencies.

Each call shuffles the item pools so results differ on regeneration.
"""
import uuid
import random
from agent.data_store import DataStore

# ── Expanded item pools per occasion ─────────────────────────────────────────
# Each pool has enough variety to produce 4-5 distinct combinations.

TOPS = {
    "office": [
        {"name": "White silk blouse",         "slot": "top", "color": "white"},
        {"name": "Cream linen shirt",          "slot": "top", "color": "cream"},
        {"name": "Burgundy blouse",            "slot": "top", "color": "burgundy"},
        {"name": "Black turtleneck",           "slot": "top", "color": "black"},
        {"name": "Pale blue button-up",        "slot": "top", "color": "pale blue"},
        {"name": "Ivory wrap blouse",          "slot": "top", "color": "ivory"},
        {"name": "Sage green silk top",        "slot": "top", "color": "sage"},
    ],
    "date": [
        {"name": "Floral wrap top",            "slot": "top", "color": "floral"},
        {"name": "Strappy cami",               "slot": "top", "color": "beige"},
        {"name": "Rust knit sweater",          "slot": "top", "color": "rust"},
        {"name": "Velvet off-shoulder top",    "slot": "top", "color": "deep red"},
        {"name": "Silk cami",                  "slot": "top", "color": "champagne"},
        {"name": "Lace trim blouse",           "slot": "top", "color": "blush"},
        {"name": "Satin cowl neck top",        "slot": "top", "color": "gold"},
    ],
    "gala": [
        {"name": "Sequin evening top",         "slot": "top", "color": "gold"},
        {"name": "Floral chiffon blouse",      "slot": "top", "color": "pink"},
        {"name": "Draped satin top",           "slot": "top", "color": "champagne"},
        {"name": "Velvet corset top",          "slot": "top", "color": "burgundy"},
        {"name": "Beaded evening top",         "slot": "top", "color": "silver"},
        {"name": "Embroidered silk top",       "slot": "top", "color": "ivory"},
        {"name": "Diamante halter top",        "slot": "top", "color": "black"},
    ],
    "weekend": [
        {"name": "Striped breton top",         "slot": "top", "color": "navy/white"},
        {"name": "Linen graphic tee",          "slot": "top", "color": "white"},
        {"name": "Chunky knit sweater",        "slot": "top", "color": "oatmeal"},
        {"name": "Thermal long-sleeve",        "slot": "top", "color": "white"},
        {"name": "White oversized tee",        "slot": "top", "color": "white"},
        {"name": "Vintage band tee",           "slot": "top", "color": "black"},
        {"name": "Ribbed tank top",            "slot": "top", "color": "cream"},
    ],
    "gym": [
        {"name": "Sports bra",                 "slot": "top", "color": "black"},
        {"name": "Racerback tank",             "slot": "top", "color": "white"},
        {"name": "Thermal long-sleeve",        "slot": "top", "color": "grey"},
        {"name": "Mesh panel top",             "slot": "top", "color": "purple"},
        {"name": "Long-sleeve crop top",       "slot": "top", "color": "burnt orange"},
        {"name": "Seamless sports top",        "slot": "top", "color": "dusty rose"},
        {"name": "Zip-neck base layer",        "slot": "top", "color": "navy"},
    ],
    "travel": [
        {"name": "Linen button-down shirt",    "slot": "top", "color": "white"},
        {"name": "Breathable linen tee",       "slot": "top", "color": "sky blue"},
        {"name": "Merino wool turtleneck",     "slot": "top", "color": "camel"},
        {"name": "Chambray shirt",             "slot": "top", "color": "light blue"},
        {"name": "Flannel shirt",              "slot": "top", "color": "plaid"},
        {"name": "Moisture-wicking polo",      "slot": "top", "color": "olive"},
        {"name": "Packable down vest",         "slot": "top", "color": "charcoal"},
    ],
}

BOTTOMS = {
    "office": [
        {"name": "Charcoal tailored trousers", "slot": "bottom", "color": "charcoal"},
        {"name": "Navy trousers",              "slot": "bottom", "color": "navy"},
        {"name": "Black tailored trousers",    "slot": "bottom", "color": "black"},
        {"name": "Dark grey trousers",         "slot": "bottom", "color": "dark grey"},
        {"name": "Black slim trousers",        "slot": "bottom", "color": "black"},
        {"name": "Camel wide-leg trousers",    "slot": "bottom", "color": "camel"},
        {"name": "Checked straight trousers",  "slot": "bottom", "color": "grey check"},
    ],
    "date": [
        {"name": "White wide-leg jeans",       "slot": "bottom", "color": "white"},
        {"name": "Linen midi skirt",           "slot": "bottom", "color": "cream"},
        {"name": "Dark wash jeans",            "slot": "bottom", "color": "dark blue"},
        {"name": "Black skinny jeans",         "slot": "bottom", "color": "black"},
        {"name": "High-waist trousers",        "slot": "bottom", "color": "black"},
        {"name": "Satin midi skirt",           "slot": "bottom", "color": "champagne"},
        {"name": "Leather look trousers",      "slot": "bottom", "color": "black"},
    ],
    "gala": [
        {"name": "Silk palazzo trousers",      "slot": "bottom", "color": "black"},
        {"name": "Silk midi skirt",            "slot": "bottom", "color": "blush"},
        {"name": "Wide-leg silk trousers",     "slot": "bottom", "color": "ivory"},
        {"name": "Wide-leg velvet trousers",   "slot": "bottom", "color": "black"},
        {"name": "Satin wide-leg trousers",    "slot": "bottom", "color": "black"},
        {"name": "Embellished maxi skirt",     "slot": "bottom", "color": "gold"},
        {"name": "Pleated chiffon skirt",      "slot": "bottom", "color": "silver"},
    ],
    "weekend": [
        {"name": "Light wash jeans",           "slot": "bottom", "color": "light blue"},
        {"name": "Linen shorts",               "slot": "bottom", "color": "khaki"},
        {"name": "Straight leg jeans",         "slot": "bottom", "color": "mid blue"},
        {"name": "Cargo trousers",             "slot": "bottom", "color": "olive"},
        {"name": "Straight leg jeans",         "slot": "bottom", "color": "blue"},
        {"name": "Relaxed chinos",             "slot": "bottom", "color": "tan"},
        {"name": "Wide-leg linen trousers",    "slot": "bottom", "color": "cream"},
    ],
    "gym": [
        {"name": "High-waist leggings",        "slot": "bottom", "color": "black"},
        {"name": "Bike shorts",                "slot": "bottom", "color": "black"},
        {"name": "Fleece joggers",             "slot": "bottom", "color": "charcoal"},
        {"name": "Jogger trousers",            "slot": "bottom", "color": "grey"},
        {"name": "Compression tights",         "slot": "bottom", "color": "navy"},
        {"name": "Running shorts",             "slot": "bottom", "color": "black"},
        {"name": "Flared yoga pants",          "slot": "bottom", "color": "dark green"},
    ],
    "travel": [
        {"name": "Jogger trousers",            "slot": "bottom", "color": "grey"},
        {"name": "Linen wide-leg trousers",    "slot": "bottom", "color": "sand"},
        {"name": "Slim straight jeans",        "slot": "bottom", "color": "dark blue"},
        {"name": "Chino trousers",             "slot": "bottom", "color": "khaki"},
        {"name": "Dark slim jeans",            "slot": "bottom", "color": "dark blue"},
        {"name": "Stretch travel trousers",    "slot": "bottom", "color": "black"},
        {"name": "Convertible cargo pants",    "slot": "bottom", "color": "olive"},
    ],
}

OUTERWEAR = {
    "office": [
        {"name": "Camel blazer",               "slot": "outerwear", "color": "camel"},
        {"name": "White blazer",               "slot": "outerwear", "color": "white"},
        {"name": "Grey wool blazer",           "slot": "outerwear", "color": "grey"},
        {"name": "Long wool coat",             "slot": "outerwear", "color": "camel"},
        {"name": "Navy blazer",                "slot": "outerwear", "color": "navy"},
        {"name": "Cream structured blazer",    "slot": "outerwear", "color": "cream"},
        {"name": "Black double-breasted coat", "slot": "outerwear", "color": "black"},
    ],
    "date": [
        {"name": "Denim jacket",               "slot": "outerwear", "color": "blue"},
        {"name": "Linen blazer",               "slot": "outerwear", "color": "tan"},
        {"name": "Leather jacket",             "slot": "outerwear", "color": "black"},
        {"name": "Faux fur coat",              "slot": "outerwear", "color": "cream"},
        {"name": "Black blazer",               "slot": "outerwear", "color": "black"},
        {"name": "Cropped trench coat",        "slot": "outerwear", "color": "beige"},
        {"name": "Velvet blazer",              "slot": "outerwear", "color": "dark green"},
    ],
    "gala": [
        {"name": "Satin blazer",               "slot": "outerwear", "color": "black"},
        {"name": "Pearl-embellished jacket",   "slot": "outerwear", "color": "ivory"},
        {"name": "Sheer organza cape",         "slot": "outerwear", "color": "white"},
        {"name": "Tailored tuxedo jacket",     "slot": "outerwear", "color": "black"},
        {"name": "Faux fur stole",             "slot": "outerwear", "color": "white"},
        {"name": "Embellished evening jacket", "slot": "outerwear", "color": "gold"},
        {"name": "Silk kimono wrap",           "slot": "outerwear", "color": "floral"},
    ],
    "weekend": [
        {"name": "White denim jacket",         "slot": "outerwear", "color": "white"},
        {"name": "Linen overshirt",            "slot": "outerwear", "color": "sage"},
        {"name": "Oversized flannel shirt",    "slot": "outerwear", "color": "plaid"},
        {"name": "Puffer jacket",              "slot": "outerwear", "color": "black"},
        {"name": "Denim jacket",               "slot": "outerwear", "color": "blue"},
        {"name": "Sherpa fleece jacket",       "slot": "outerwear", "color": "cream"},
        {"name": "Lightweight bomber",         "slot": "outerwear", "color": "olive"},
    ],
    "gym": [
        {"name": "Zip-up hoodie",              "slot": "outerwear", "color": "grey"},
        {"name": "Light windbreaker",          "slot": "outerwear", "color": "neon green"},
        {"name": "Heavyweight hoodie",         "slot": "outerwear", "color": "black"},
        {"name": "Track jacket",               "slot": "outerwear", "color": "white"},
        {"name": "Quarter-zip pullover",       "slot": "outerwear", "color": "black"},
        {"name": "Performance fleece",         "slot": "outerwear", "color": "charcoal"},
        {"name": "Packable rain jacket",       "slot": "outerwear", "color": "yellow"},
    ],
    "travel": [
        {"name": "Lightweight bomber jacket",  "slot": "outerwear", "color": "olive"},
        {"name": "Linen shirt overshirt",      "slot": "outerwear", "color": "white"},
        {"name": "Packable puffer jacket",     "slot": "outerwear", "color": "black"},
        {"name": "Lightweight trench coat",    "slot": "outerwear", "color": "beige"},
        {"name": "Softshell jacket",           "slot": "outerwear", "color": "navy"},
        {"name": "Merino cardigan",            "slot": "outerwear", "color": "grey"},
        {"name": "Reversible puffer vest",     "slot": "outerwear", "color": "black"},
    ],
}

COLOR_PALETTES = [
    "earth tones", "monochrome", "neutral classics", "warm tones",
    "cool blues", "pastel tones", "bold contrast", "muted elegance",
]

STYLE_LABELS = {
    "office":  "Business Casual",
    "date":    "Smart Casual",
    "gala":    "Formal Evening",
    "weekend": "Weekend Casual",
    "gym":     "Activewear",
    "travel":  "Travel Casual",
}

# Slight category variations to make each outfit feel distinct
CATEGORY_VARIANTS = {
    "office":  ["Business Casual", "Office Chic", "Corporate Smart", "Workwear Elevated", "Professional Edge"],
    "date":    ["Smart Casual", "Date Night", "Evening Casual", "Romantic Chic", "Effortless Glam"],
    "gala":    ["Formal Evening", "Black Tie", "Cocktail Glam", "Red Carpet", "Evening Luxury"],
    "weekend": ["Weekend Casual", "Off-Duty Cool", "Relaxed Style", "Weekend Vibes", "Casual Comfort"],
    "gym":     ["Activewear", "Gym Ready", "Sport Chic", "Athletic Luxe", "Fitness Style"],
    "travel":  ["Travel Casual", "Jet-Set Style", "Adventure Ready", "Comfort Travel", "Explorer Chic"],
}


class OutfitEngineTool:

    async def run(self, inputs: dict, store: DataStore) -> dict:
        request  = inputs.get("_request")
        occasion = getattr(request, "occasion", "office")
        season   = getattr(request, "season",   "all")

        # Get item pools for this occasion (fall back to office if unknown)
        tops      = list(TOPS.get(occasion,     TOPS["office"]))
        bottoms   = list(BOTTOMS.get(occasion,  BOTTOMS["office"]))
        outerwears= list(OUTERWEAR.get(occasion, OUTERWEAR["office"]))
        categories= CATEGORY_VARIANTS.get(occasion, [STYLE_LABELS.get(occasion, "Casual")])

        # Shuffle all pools — this is what makes regeneration feel different
        random.shuffle(tops)
        random.shuffle(bottoms)
        random.shuffle(outerwears)
        random.shuffle(COLOR_PALETTES)

        outfits = []
        num_outfits = 5

        for i in range(num_outfits):
            # Pick one item from each slot (cycling through the shuffled lists)
            top      = tops[i % len(tops)]
            bottom   = bottoms[i % len(bottoms)]
            outerwear= outerwears[i % len(outerwears)]
            category = categories[i % len(categories)]
            palette  = COLOR_PALETTES[i % len(COLOR_PALETTES)]

            # Random compatibility score between 0.85 and 0.98
            score = round(random.uniform(0.85, 0.98), 2)

            outfit_id = "OUT-" + str(uuid.uuid4())[:6].upper()

            outfits.append({
                "id":                  outfit_id,
                "category":            category,
                "occasions":           [occasion],
                "items":               [top, bottom, outerwear],
                "compatibility_score": score,
                "style_tags":          [occasion, season, category.lower().replace(" ", "-")],
                "color_palette":       palette,
                "image_url":           "",   # filled in by ImageGeneratorTool
            })

        return {"ok": True, "outfits": outfits}
