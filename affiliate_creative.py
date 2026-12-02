"""Low-cost, listing-backed affiliate creative generation."""
import hashlib
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

STYLES = ("direct", "project", "educational")
TEMPLATES = ("catalog", "editorial", "workshop")
BRAND = "SALVAGE PARTS DEPOT"

def choose_style(item_id):
    bucket = int(hashlib.sha256(str(item_id).encode()).hexdigest()[:8], 16) % 10
    return "direct" if bucket < 4 else "project" if bucket < 8 else "educational"

def choose_template(item_id):
    return TEMPLATES[int(hashlib.sha256(("template:" + str(item_id)).encode()).hexdigest()[:8], 16) % len(TEMPLATES)]

def listing_headline(product):
    # Search categories are not evidence of a product's brand or fitment.
    text = re.sub(r"\s+", " ", product.title or "").strip()
    text = re.sub(r"^[【\[\s]+|[】\]\s]+$", "", text)
    return text or "eBay listing"

def _product_group(text):
    lower = text.lower()
    if re.search(r"\bfilament\b", lower) and not re.search(r"\b(dryer|sensor|holder|runout|storage)\b", lower):
        return "filament"
    if re.search(r"\b(honda|cb750|cb900)\b", lower):
        return "motorcycle"
    if re.search(r"\b(3d printer|3d printing|hotend|extruder|bambu|creality|ender)\b", lower):
        return "printer"
    return "general"


def _shorten(text, limit):
    if len(text) <= limit:
        return text
    short = text[:limit-1].rsplit(" ", 1)[0] or text[:limit-1]
    return short.rstrip(" |,-") + "…"


def copy_for(product, style):
    raw = listing_headline(product)
    group = _product_group(raw)
    # Retain seller-supplied fitment wording; do not convert "for X" into a brand claim.
    clean = re.sub(r"\b(?:hot sale|best deal|fast shipping|free shipping)\b", "", raw, flags=re.I)
    clean = re.sub(r"\s+", " ", clean).strip(" |,-") or raw
    lead = {"filament": "3D Printer Filament", "motorcycle": "Motorcycle Parts", "printer": "3D Printer Parts", "general": "Parts & Supplies"}[group]
    suffix = {"direct": lead, "project": "Project Parts", "educational": "Buying Guide"}[style]
    if group == "filament":
        material = re.search(r"\b(PLA|PETG|TPU|ASA|ABS)\b", clean, re.I)
        diameter = re.search(r"\b(?:1\.75|2\.85|3(?:\.0+)?)\s*mm\b", clean, re.I)
        prefix = (material.group(0).upper() + " ") if material else ""
        prefix += "Filament"
        if diameter:
            prefix += " " + diameter.group(0)
        headline = prefix + " | " + clean
    else:
        headline = clean
    if suffix.lower() not in headline.lower():
        headline = _shorten(headline, 100 - len(suffix) - 3) + " | " + suffix
    else:
        headline = _shorten(headline, 100)
    project = {
        "filament": "Planning a 3D printing project? Match the listed material and diameter to your printer and slicer profile.",
        "motorcycle": "Planning a motorcycle restoration? Compare the listed model, year, part number and mounting points with your service documentation.",
        "printer": "Planning printer maintenance or an upgrade? Compare the listed model, part number and connections with your printer documentation.",
        "general": "Planning a repair or DIY project? Compare the listed dimensions and specifications with your project requirements.",
    }
    educational = {
        "filament": "When choosing filament, compare material, diameter and spool size. Follow your printer manufacturer's material guidance.",
        "motorcycle": "When selecting motorcycle parts, compare part numbers, condition and documented fitment before purchasing.",
        "printer": "When selecting printer components, compare documented compatibility, dimensions and the exact part number before purchasing.",
        "general": "When comparing components, check the exact part number, dimensions, condition and documented compatibility before purchasing.",
    }
    context = {"direct": "Compare the listed specifications, condition and current availability.", "project": project[group], "educational": educational[group]}[style]
    condition = f" Listed condition: {product.condition}." if product.condition else ""
    disclosure = " Affiliate link: I may earn a commission from qualifying purchases."
    tail = condition + " " + context + " View the current eBay listing for details."
    description = _shorten(raw, max(1, 500-len(disclosure)-len(tail)-1)) + "." + tail
    description = description[:500-len(disclosure)].rstrip() + disclosure
    return headline, description


def font(size, bold=False):
    paths = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()

def text_box(draw, text, box, color, size=65, bold=True):
    x, y, w, h = box
    # Wrap by measured pixels, including exceptionally long unbroken tokens.
    for n in range(size, 15, -2):
        f = font(n, bold)
        lines = []
        line = ""
        for word in text.split():
            if draw.textlength(word, font=f) > w:
                break
            candidate = (line + " " + word).strip()
            if draw.textlength(candidate, font=f) <= w:
                line = candidate
            else:
                lines.append(line)
                line = word
        else:
            if line:
                lines.append(line)
            step = n + 9
            if len(lines) * step <= h:
                for i, row in enumerate(lines):
                    draw.text((x, y+i*step), row, font=f, fill=color, anchor="lt")
                return
    # A concise overlay is preferable to unreadable or clipped text.
    f = font(20, bold)
    short = text
    while short and draw.textlength(short + "...", font=f) > w:
        short = short[:-1]
    draw.text((x, y), short + "...", font=f, fill=color, anchor="lt")

def render_product(input_path, output_path, headline, style, template):
    if style not in STYLES or template not in TEMPLATES:
        raise ValueError("Unknown creative style or template")
    dark, cream, orange = "#172631", "#F7F4ED", "#B94C20"
    canvas = Image.new("RGB", (1000, 1500), cream)
    d = ImageDraw.Draw(canvas)
    kicker = {"direct": "PARTS & SUPPLIES", "project": "PROJECT PARTS", "educational": "BUYING GUIDE"}[style]
    if template == "catalog":
        d.rectangle((0,0,1000,120), fill=dark)
        text_box(d, BRAND, (55,42,890,55), "white", 34)
        text_box(d, kicker, (55,155,890,40), orange, 28)
        text_box(d, headline, (55,210,890,245), dark, 60)
        photo_box = (45,480,910,850)
    elif template == "editorial":
        photo_box = (0,0,1000,970)
        d.rectangle((0,970,1000,1500), fill=dark)
        text_box(d, kicker, (55,1000,890,42), "#F6B68E", 30)
        text_box(d, headline, (55,1060,890,250), "white", 58)
        text_box(d, BRAND, (55,1330,890,50), "white", 28)
    else:
        d.rectangle((0,0,1000,380), fill=dark)
        d.rectangle((0,0,22,1500), fill=orange)
        text_box(d, BRAND, (55,45,890,48), "white", 31)
        text_box(d, kicker, (55,105,890,42), "#F6B68E", 27)
        text_box(d, headline, (55,160,890,195), "white", 52)
        photo_box = (55,410,890,910)
    x,y,w,h = photo_box
    canvas.paste("white", (x,y,x+w,y+h))
    with Image.open(input_path) as original:
        photo = ImageOps.contain(ImageOps.exif_transpose(original).convert("RGB"), (w-20,h-20), Image.Resampling.LANCZOS)
        canvas.paste(photo,(x+(w-photo.width)//2,y+(h-photo.height)//2))
    d.rectangle((0,1400,1000,1500), fill=orange)
    text_box(d, "VIEW LISTING ON EBAY", (55,1430,890,55), "white", 36)
    path=Path(output_path)
    path.parent.mkdir(parents=True,exist_ok=True)
    canvas.save(path,format="JPEG",quality=93,optimize=True)
    return str(path.resolve())
