"""Lámina antes | ahora de las previas presentes en previas_v2/."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent
fs = sorted((D / "previas_v2").glob("*.png"))
W, H, P = 800, 450, 8
L = Image.new("RGB", (2 * W + 3 * P, len(fs) * (H + 30 + P) + P), "#151a26")
d = ImageDraw.Draw(L)
f = ImageFont.truetype("DejaVuSans.ttf", 18)
for i, n in enumerate(fs):
    y = P + i * (H + 30 + P)
    for j, (c, t) in enumerate((("previas", "antes"), ("previas_v2", "ahora"))):
        x = P + j * (W + P)
        L.paste(Image.open(D / c / n.name).convert("RGB").resize((W, H), Image.LANCZOS), (x, y))
        d.text((x, y + H + 4), f"{n.stem} · {t}", fill="#eee4d8", font=f)
L.save(D / "Antes_y_ahora.jpg", quality=92)
