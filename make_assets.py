"""Genera wallpaper Ubuntu 26 e iconos (PNG 256 + ICO) sin dependencias externas de imagen."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
ICONS = OUT / "icons"
ICONS.mkdir(parents=True, exist_ok=True)

AUBERGINE = (44, 0, 30)      # #2C001E
AUBERGINE2 = (58, 2, 38)
ORANGE = (233, 84, 32)       # #E95420
AMBER = (255, 178, 84)

def font(size, bold=False, mono=False):
    cands = []
    if mono:
        cands += [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\courbd.ttf"]
    cands += [r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
              r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"]
    for p in cands:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()

def vgrad(w, h, top, bottom):
    strip = Image.new("RGB", (1, 256))
    for y in range(256):
        t = y / 255
        strip.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return strip.resize((w, h), Image.BICUBIC)

# ---------------------------------------------------------------- wallpapers
WALLPAPERS_DIR = OUT / "wallpapers"
PREVIEWS_DIR = OUT / "previews"

def wave_wallpaper(path, preview_path, top, bottom, bands, glow=(255, 150, 50),
                   base_y=0.52, lines=False, stars=False, dunes=False, seed=1,
                   vignette=(10, 0, 8)):
    W, H = 3840, 2160
    small = Image.new("RGB", (64, 64)); px = small.load()
    for y in range(64):
        for x in range(64):
            t = (x + y) / 126
            px[x, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    img = small.resize((W, H), Image.BICUBIC).convert("RGBA")
    for alpha, amp, thick, col, phase in bands:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        pts_top, pts_bot = [], []
        for x in range(-200, W + 200, 40):
            y = H * base_y + amp * math.sin(x / 900 + phase) + amp * 0.35 * math.sin(x / 340 + phase * 2)
            pts_top.append((x, y)); pts_bot.append((x, y + thick))
        d.polygon(pts_top + pts_bot[::-1], fill=col + (alpha,))
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(90)))
    if stars:
        rng = random.Random(seed)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        for _ in range(900):
            x, y = rng.randrange(W), rng.randrange(int(H * 0.75))
            r = rng.choice([1, 1, 2, 2, 3]); a = rng.randrange(60, 220)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(1)))
    if dunes:
        for frac, col, amp, phase in [(0.74, (196, 96, 32), 90, 0.0), (0.84, (150, 58, 22), 110, 1.7), (0.93, (96, 30, 16), 80, 3.4)]:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
            pts = [(x, H * frac + amp * math.sin(x / 700 + phase)) for x in range(-100, W + 100, 40)]
            d.polygon(pts + [(W + 100, H), (-100, H)], fill=col + (235,))
            img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(25)))
    glow_img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow_img)
    cx, cy = int(W * 0.82), int(H * 0.78)
    for r, a in [(900, 10), (650, 22), (420, 38), (220, 60)]:
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=glow + (a,))
    img = Image.alpha_composite(img, glow_img.filter(ImageFilter.GaussianBlur(120)))
    if lines:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        for off, a, wd in [(0, 130, 6), (26, 70, 3), (-20, 50, 3)]:
            pts = [(x, H * base_y + 260 * math.sin(x / 900) + off) for x in range(0, W, 30)]
            ld.line(pts, fill=(255, 200, 120, a), width=wd)
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(4)))
    vig = Image.new("L", (W, H), 0); vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.25, -H * 0.25, W * 1.25, H * 1.25], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(300))
    img = Image.composite(img, Image.new("RGBA", (W, H), vignette + (255,)), vig).convert("RGB")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, quality=90)
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    img.resize((640, 360), Image.LANCZOS).save(preview_path)
    print("wallpaper", path.name, img.size)

def make_wallpapers():
    WALLPAPERS_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    variants = [
        ("aubergine", AUBERGINE, (92, 6, 44),
         [(90, 260, 520, (233, 84, 32), 0.0), (70, 320, 640, (168, 32, 66), 1.2),
          (55, 200, 420, (255, 140, 40), 2.4), (80, 380, 760, (70, 4, 48), 4.0),
          (45, 150, 300, (255, 190, 90), 5.1)],
         dict(lines=True)),
        ("resolute", (74, 10, 40), (214, 74, 18),
         [(110, 300, 560, (255, 120, 30), 0.6), (85, 240, 480, (255, 164, 60), 2.0),
          (70, 360, 680, (160, 30, 66), 3.8), (50, 170, 340, (255, 210, 110), 5.2)],
         dict(lines=True, glow=(255, 170, 60), base_y=0.46)),
        ("nebula", (10, 8, 34), (52, 18, 78),
         [(80, 260, 540, (96, 44, 168), 0.9), (60, 330, 660, (44, 84, 190), 2.6),
          (55, 190, 400, (150, 60, 160), 4.4)],
         dict(stars=True, glow=(160, 110, 255), vignette=(4, 2, 14))),
        ("sahara", (128, 54, 22), (240, 126, 46),
         [(70, 180, 380, (255, 168, 80), 1.1), (55, 140, 300, (255, 205, 120), 3.0)],
         dict(dunes=True, glow=(255, 190, 90), base_y=0.34, vignette=(40, 10, 4))),
    ]
    for wid, top, bottom, bands, kw in variants:
        wave_wallpaper(WALLPAPERS_DIR / f"{wid}.jpg", PREVIEWS_DIR / f"{wid}.png",
                       top, bottom, bands, **kw)
    # legacy default (compatibilidad con versiones anteriores)
    (OUT / "wallpaper.jpg").write_bytes((WALLPAPERS_DIR / "aubergine.jpg").read_bytes())
    print("wallpaper.jpg (legacy copy)")

# ---------------------------------------------------------------- icons
def canvas():
    return Image.new("RGBA", (256, 256), (0, 0, 0, 0))

def shadow_bg(img, shape="roundrect", color=ORANGE):
    """Background rounded-square or circle with vertical gradient + soft shadow."""
    sh = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    if shape == "circle":
        sd.ellipse([28, 36, 228, 236], fill=(0, 0, 0, 90))
    else:
        sd.rounded_rectangle([28, 36, 228, 236], 44, fill=(0, 0, 0, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(sh)
    bg = vgrad(200, 200, tuple(min(255, c + 28) for c in color), tuple(max(0, c - 42) for c in color)).convert("RGBA")
    mask = Image.new("L", (200, 200), 0)
    md = ImageDraw.Draw(mask)
    if shape == "circle":
        md.ellipse([0, 0, 199, 199], fill=255)
    else:
        md.rounded_rectangle([0, 0, 199, 199], 44, fill=255)
    img.paste(bg, (28, 28), mask)
    # top highlight
    hl = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    if shape == "circle":
        hd.ellipse([36, 34, 220, 150], fill=(255, 255, 255, 38))
    else:
        hd.rounded_rectangle([28, 28, 228, 120], 44, fill=(255, 255, 255, 32))
    hl = hl.filter(ImageFilter.GaussianBlur(14))
    m2 = Image.new("L", (256, 256), 0)
    ImageDraw.Draw(m2).ellipse([28, 28, 228, 228], fill=255) if shape == "circle" else \
        ImageDraw.Draw(m2).rounded_rectangle([28, 28, 228, 228], 44, fill=255)
    img.alpha_composite(ImageChops.multiply(hl, m2.convert("RGBA") if False else hl.split()[3].point(lambda v: v).convert("RGBA")) if False else hl)
    return ImageDraw.Draw(img)

def save_icon(img, name):
    img.save(ICONS / f"{name}.png")
    img.save(ICONS / f"{name}.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon", name)

def icon_ubuntu():
    img = canvas(); d = shadow_bg(img, "circle", ORANGE)
    # Circle of Friends: 5 people around a centre
    cx, cy, R = 128, 128, 66
    people = [(cx + R * math.cos(math.radians(-90 + i * 72)), cy + R * math.sin(math.radians(-90 + i * 72))) for i in range(5)]
    for i in range(5):
        start = -90 + i * 72 + 18
        d.arc([cx - R, cy - R, cx + R, cy + R], start, start + 36, fill=(255, 255, 255, 255), width=11)
    for (x, y) in people:
        d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=(255, 255, 255, 255))
    d.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(255, 255, 255, 255))
    save_icon(img, "ubuntu")

def icon_browser():
    img = canvas(); d = shadow_bg(img, "circle", (240, 120, 30))
    d.ellipse([72, 86, 196, 210], fill=(38, 98, 190, 255))          # blue globe
    d.pieslice([52, 52, 204, 204], 200, 130, fill=(255, 150, 40, 255))  # fox swoosh approx
    d.line([(84, 96), (128, 128), (178, 92)], fill=(255, 205, 110, 255), width=14)
    d.ellipse([104, 108, 152, 156], fill=(70, 140, 220, 255))
    save_icon(img, "browser")

def icon_files():
    img = canvas(); d = shadow_bg(img, "roundrect", (245, 160, 28))
    d.polygon([(52, 92), (52, 196), (204, 196), (204, 116), (118, 116), (96, 92)], fill=(255, 205, 90, 255))
    d.polygon([(52, 104), (204, 104), (196, 196), (60, 196)], fill=(255, 176, 32, 255))
    d.line([(64, 128), (192, 128)], fill=(255, 224, 150, 255), width=8)
    save_icon(img, "files")
    save_icon(img.copy(), "folder")  # carpeta generica estilo Yaru

def icon_terminal():
    img = canvas(); d = shadow_bg(img, "roundrect", (38, 34, 40))
    d.text((58, 74), ">_", font=font(74, True, True), fill=(110, 255, 140, 255))
    d.rectangle([58, 168, 140, 182], fill=(255, 255, 255, 235))
    save_icon(img, "terminal")

def icon_software():
    img = canvas(); d = shadow_bg(img, "roundrect", ORANGE)
    d.rounded_rectangle([68, 96, 188, 208], 16, fill=(255, 255, 255, 255))
    d.arc([98, 56, 158, 116], 180, 360, fill=(255, 255, 255, 255), width=14)
    d.text((108, 124), "A", font=font(72, True), fill=ORANGE)
    save_icon(img, "software")

def icon_editor():
    img = canvas(); d = shadow_bg(img, "roundrect", (250, 250, 250))
    d.rounded_rectangle([74, 48, 182, 208], 10, fill=(255, 255, 255, 255), outline=(200, 200, 200, 255), width=3)
    d.polygon([(150, 48), (182, 80), (150, 80)], fill=(220, 220, 220, 255))
    for i, y in enumerate([104, 128, 152, 176]):
        d.line([(90, y), (166 if i < 3 else 138, y)], fill=(90, 130, 200, 255), width=8)
    save_icon(img, "editor")

def icon_mail():
    img = canvas(); d = shadow_bg(img, "roundrect", (44, 110, 210))
    d.rounded_rectangle([48, 84, 208, 182], 12, fill=(255, 255, 255, 255))
    d.polygon([(52, 88), (128, 140), (204, 88)], outline=(44, 110, 210, 255), width=10)
    save_icon(img, "mail")

def icon_calc():
    img = canvas(); d = shadow_bg(img, "roundrect", (52, 56, 66))
    d.rounded_rectangle([66, 56, 190, 96], 8, fill=(255, 200, 120, 255))
    for r in range(3):
        for c in range(3):
            x, y = 76 + c * 38, 116 + r * 32
            col = ORANGE if (r == 2 and c == 2) else (235, 235, 235, 255)
            d.rounded_rectangle([x, y, x + 26, y + 22], 6, fill=col)
    save_icon(img, "calc")

def icon_settings():
    img = canvas(); d = shadow_bg(img, "roundrect", (96, 96, 104))
    cx, cy = 128, 128
    for i in range(8):
        a = math.radians(i * 45)
        x1, y1 = cx + 52 * math.cos(a), cy + 52 * math.sin(a)
        x2, y2 = cx + 82 * math.cos(a), cy + 82 * math.sin(a)
        d.line([x1, y1, x2, y2], fill=(240, 240, 240, 255), width=26)
    d.ellipse([cx - 58, cy - 58, cx + 58, cy + 58], fill=(240, 240, 240, 255))
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(110, 110, 118, 255))
    save_icon(img, "settings")

def icon_trash():
    img = canvas(); d = shadow_bg(img, "roundrect", (120, 122, 130))
    d.polygon([(84, 96), (172, 96), (162, 206), (94, 206)], fill=(235, 235, 235, 255))
    d.rectangle([72, 80, 184, 96], fill=(215, 215, 215, 255))
    d.rectangle([112, 62, 144, 80], fill=(215, 215, 215, 255))
    for x in (106, 128, 150):
        d.line([(x, 112), (x, 192)], fill=(150, 150, 150, 255), width=8)
    save_icon(img, "trash")

def icon_pc():
    img = canvas(); d = shadow_bg(img, "roundrect", (58, 62, 72))
    d.rounded_rectangle([52, 62, 204, 168], 10, fill=(24, 24, 30, 255))
    d.rounded_rectangle([62, 72, 194, 158], 6, fill=(233, 84, 32, 255))
    d.polygon([(112, 184), (144, 184), (152, 202), (104, 202)], fill=(200, 200, 205, 255))
    d.rectangle([88, 202, 168, 210], fill=(200, 200, 205, 255))
    save_icon(img, "pc")

def icon_network():
    img = canvas(); d = shadow_bg(img, "circle", (44, 110, 210))
    d.ellipse([70, 66, 186, 182], outline=(255, 255, 255, 255), width=9)
    d.line([(70, 124), (186, 124)], fill=(255, 255, 255, 255), width=8)
    d.arc([100, 66, 156, 182], 90, 270, fill=(255, 255, 255, 255), width=8)
    d.arc([100, 66, 156, 182], -90, 90, fill=(255, 255, 255, 255), width=8)
    save_icon(img, "network")

def icon_userhome():
    img = canvas(); d = shadow_bg(img, "roundrect", (245, 160, 28))
    d.polygon([(52, 92), (52, 196), (204, 196), (204, 116), (118, 116), (96, 92)], fill=(255, 205, 90, 255))
    d.polygon([(52, 104), (204, 104), (196, 196), (60, 196)], fill=(255, 176, 32, 255))
    d.ellipse([108, 96, 148, 136], fill=(255, 255, 255, 255))
    d.pieslice([92, 128, 164, 196], 180, 360, fill=(255, 255, 255, 255))
    save_icon(img, "userhome")

def icon_pictures():
    img = canvas(); d = shadow_bg(img, "roundrect", (122, 80, 190))
    d.rounded_rectangle([56, 76, 200, 184], 10, fill=(255, 255, 255, 255))
    d.ellipse([82, 94, 108, 120], fill=(255, 190, 60, 255))
    d.polygon([(64, 176), (112, 122), (144, 156), (166, 132), (192, 176)], fill=(70, 150, 90, 255))
    save_icon(img, "pictures")

def icon_music():
    img = canvas(); d = shadow_bg(img, "roundrect", (214, 74, 40))
    d.polygon([(96, 76), (176, 62), (176, 150), (96, 164)], fill=(255, 255, 255, 255))
    for x, y in [(82, 158), (162, 144)]:
        d.ellipse([x - 18, y - 13, x + 18, y + 13], fill=(255, 255, 255, 255))
    d.line([(96, 76), (96, 158)], fill=(255, 255, 255, 255), width=10)
    d.line([(176, 62), (176, 144)], fill=(255, 255, 255, 255), width=10)
    save_icon(img, "music")

def icon_videos():
    img = canvas(); d = shadow_bg(img, "roundrect", (42, 42, 52))
    d.polygon([(96, 84), (96, 172), (176, 128)], fill=(255, 255, 255, 255))
    save_icon(img, "videos")

def icon_downloads():
    img = canvas(); d = shadow_bg(img, "roundrect", (40, 160, 90))
    d.polygon([(116, 64), (140, 64), (140, 124), (164, 124), (128, 164), (92, 124), (116, 124)], fill=(255, 255, 255, 255))
    d.rectangle([72, 176, 184, 190], fill=(255, 255, 255, 255))
    save_icon(img, "downloads")

def icon_archive():
    img = canvas(); d = shadow_bg(img, "roundrect", (96, 84, 120))
    d.rounded_rectangle([66, 84, 190, 200], 10, fill=(235, 225, 200, 255))
    d.rectangle([118, 84, 138, 200], fill=(150, 130, 90, 255))
    d.rectangle([114, 104, 142, 132], fill=(255, 255, 255, 255), outline=(110, 95, 60, 255), width=4)
    for y in (150, 166, 182):
        d.line([(122, y), (134, y)], fill=(110, 95, 60, 255), width=5)
    save_icon(img, "archive")

def _doc_icon(name, band, letter):
    img = canvas(); d = shadow_bg(img, "roundrect", (250, 250, 250))
    d.rounded_rectangle([74, 48, 182, 208], 10, fill=(255, 255, 255, 255), outline=(200, 200, 200, 255), width=3)
    d.rectangle([74, 48, 182, 92], fill=band + (255,))
    d.text((106, 54), letter, font=font(34, True), fill=(255, 255, 255, 255))
    for y in (116, 140, 164, 188):
        d.line([(92, y), (164, y)], fill=(170, 175, 185, 255), width=7)
    save_icon(img, name)

def icon_pdf():
    _doc_icon("pdf", (200, 40, 40), "PDF")

def icon_docx():
    _doc_icon("docx", (44, 100, 200), "W")

def icon_xlsx():
    _doc_icon("xlsx", (40, 160, 80), "X")

def icon_pptx():
    _doc_icon("pptx", (220, 100, 30), "P")

def icon_apps():
    img = canvas(); d = shadow_bg(img, "roundrect", (70, 36, 58))
    for r in range(3):
        for c in range(3):
            x, y = 72 + c * 56, 72 + r * 56
            d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=(255, 255, 255, 255))
    save_icon(img, "apps")

if __name__ == "__main__":
    make_wallpapers()
    for fn in (icon_ubuntu, icon_browser, icon_files, icon_terminal, icon_software,
               icon_editor, icon_mail, icon_calc, icon_settings, icon_apps, icon_trash,
               icon_pc, icon_network, icon_userhome, icon_pictures, icon_music,
               icon_videos, icon_downloads, icon_archive, icon_pdf, icon_docx, icon_xlsx, icon_pptx):
        fn()
    print("assets OK ->", OUT)
