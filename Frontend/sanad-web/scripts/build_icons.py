"""Build the Sanad mark (« سند ») for all PWA sizes and the Keycloak login page. Needs Segoe UI (Windows)."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
LOGIN = ROOT.parents[1] / "Backend/Infrastructure/keycloak/themes/sanad/login/resources/img/logo.png"
SIZES = (72, 96, 128, 144, 152, 192, 384, 512)
# Formes contextuelles dans l'ordre visuel (gauche à droite) : dal final, noun médian, sin initial.
WORD = "\uFEAA\uFEE8\uFEB3"
BLUE, WHITE = "#2148c7", "#ffffff"


def mark(size: int, background: str, color: str) -> Image.Image:
    big = 1024
    image = Image.new("RGBA", (big, big), background)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 400)
    ImageDraw.Draw(image).text((big / 2, big / 2), WORD, font=font, fill=color, anchor="mm")
    return image.resize((size, size), Image.LANCZOS)


for size in SIZES:
    mark(size, BLUE, WHITE).save(ROOT / "public" / "icons" / f"icon-{size}x{size}.png")
mark(128, BLUE, WHITE).save(ROOT / "public" / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
mark(256, WHITE, BLUE).save(LOGIN)
