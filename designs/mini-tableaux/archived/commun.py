"""Ce que partagent les mini-tableaux (15 x 20 cm, 40 unités de dessin par centimètre)."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
CM = 40
CREAM, PINK, YELLOW, OCHRE, GREEN, LEAF, RED, WHITE, INK = "#FBF1DC", "#F4A9BC", "#F7C93B", "#E39F1E", "#2F6B4A", "#7DB36A", "#D7263D", "#FFFDF6", "#1E2033"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
STYLE = ("body{margin:0;padding:32px;background:#FDF8EE;font-family:Helvetica;color:#17193A;display:flex;gap:18px}div{width:186px}svg{border-radius:4px;box-shadow:0 6px 16px #0003}"
         "b{display:block;margin-top:14px;font-size:15px}p{margin:4px 0;font-size:13px;line-height:1.35;color:#55566F}")


def background(colour: str) -> str:
    return f'<rect width="600" height="800" fill="{colour}"/>'


def path(d: str, fill: str) -> str:
    return f'<path d="{d}" fill="{fill}"/>'


def line(d: str, colour: str, width: float) -> str:
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


def disc(x: float, y: float, r: float, fill: str) -> str:
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def oval(x: float, y: float, rx: float, ry: float, fill: str, turn: float = 0) -> str:
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" transform="rotate({turn} {x} {y})"/>'


def at(x: float, y: float, turn: float, inside: str, sx: float = 1, sy: float | None = None) -> str:
    return f'<g transform="translate({x},{y}) rotate({turn}) scale({sx},{sx if sy is None else sy})">{inside}</g>'


def leaf(x: float, y: float, turn: float, fill: str, size: float = 1) -> str:
    return at(x, y, turn, path("M0,0 C30,-52 104,-58 150,-6 C104,34 34,38 0,0z", fill), size)


def veins(x: float, y: float, turn: float, colour: str, size: float = 1) -> str:
    return at(x, y, turn, line("M16,-3 C64,-14 98,-14 128,-6 M62,-11 L76,-30 M92,-12 L106,-28 M66,-10 L80,10 M96,-11 L108,6", colour, 5), size)


def mirror(inside: str) -> str:
    """Le même dessin, et son reflet par rapport au milieu de la toile."""
    return inside + f'<g transform="translate(600,0) scale(-1,1)">{inside}</g>'


def outline(drawing: str) -> str:
    """Le modèle à décalquer : les mêmes formes, au trait."""
    drawing = re.sub(r'fill="none" stroke="#[^"]+" stroke-width="[^"]+"', 'fill="none" stroke="#333" stroke-width="3"', drawing)
    return background("#fff") + re.sub(r'fill="#[^"]+"', 'fill="#fff" stroke="#333" stroke-width="3"', drawing)


def picture(drawing: str, width: int = 186) -> str:
    return f'<svg viewBox="0 0 600 800" width="{width}">{drawing}</svg>'


def photograph(page: Path, width: int, height: int) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--force-device-scale-factor=2", f"--window-size={width},{height}",
                        f"--screenshot={page.with_suffix('.png')}", f"--user-data-dir={profile}", page.as_uri()], check=True, capture_output=True, timeout=60)


def sheet(name: str, title: str, model: str, steps: list[tuple[str, str, str]]) -> None:
    """steps : (titre, texte, ce que l'étape ajoute). Écrit NAME.html, et NAME.png avec --image."""
    cards, done = [f"<div>{picture(model)}<b>À décalquer</b><p>Le modèle à imprimer.</p></div>"], ""
    for i, (head, text, added) in enumerate(steps, 1):
        done += added
        cards.append(f"<div>{picture(done)}<b>{i}. {head}</b><p>{text}</p></div>")
    page = HERE / f"{name}.html"
    page.write_text(f'<!doctype html><meta charset="utf-8"><title>{title}</title><style>{STYLE}</style>{"".join(cards)}', encoding="utf-8")
    if "--image" in sys.argv:
        photograph(page, 64 + 204 * len(cards) - 18, 460 if max(len(t) for _, t, _ in steps) < 260 else 660)


ORANGE, BLUE, SKY, LILAC, NAVY, HOTPINK = "#F2662B", "#3D5BC9", "#8FCFCB", "#B79BE0", "#24406B", "#EE6C94"


def band(x: float, y: float, w: float, h: float, fill: str, round_: float = 0) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{round_}" fill="{fill}"/>'


def stripes(colour: str, width: float, height: float = 800) -> str:
    """Une rayure verticale sur deux, à partir du bord gauche."""
    return "".join(band(x * width, 0, width, height, colour) for x in range(0, round(600 / width), 2))


def daisy(x: float, y: float, size: float, petals: str, heart: str) -> str:
    return at(x, y, 0, "".join(at(0, 0, a, oval(0, -26, 13, 20, petals)) for a in range(0, 360, 60)) + disc(0, 0, 13, heart), size)
