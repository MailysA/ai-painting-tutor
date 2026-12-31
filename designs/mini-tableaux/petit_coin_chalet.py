"""« Au petit coin », palette chalet de montagne : les dessins de petit_coin_chic.py, une palette différente par tableau, dans la même famille.
Écrit ensemble-petit-coin-chalet.png."""
import re

import petit_coin_chic as c
from commun import HERE, photograph

INK, GREY, CREAM, SAND, WHITE = "#2B2724", "#5E5650", "#F6E9D3", "#DCC5A0", "#FFFDF6"
FIR, FIR_D, SAGE, CAMEL, BRASS, BRASS_D = "#3B5F4C", "#1F382D", "#93A677", "#D8BC94", "#DDA23C", "#A17030"
BORDEAUX, BORDEAUX_D, FOX, CHOCOLATE, WALNUT, ROSE, ICE, ICE_D = "#8C2332", "#5C1522", "#A9522A", "#4E2A1C", "#85532F", "#D3A08A", "#A9BFC6", "#7690A0"

PALETTE = {c.INK: INK, "#565663": GREY, c.CREAM: CREAM, c.SAND: SAND, c.WHITE: WHITE, c.JADE: FIR, c.PINE: FIR_D, c.LEAF: SAGE, c.PINK: CAMEL, c.PINK_D: ROSE,
           c.MUSTARD: BRASS, c.OCHRE: BRASS_D, c.RED: BORDEAUX, c.WINE: BORDEAUX_D, c.RUST: FOX, c.BROWN: CHOCOLATE}
NIGHT, NIGHT_D, CAMEL_D = "#2F4858", "#1B2C38", "#B08D5F"

# Une palette par tableau, dans la même famille. Les couleurs de tout le tableau (ALL), puis celles d'une couche.
ICE_SHADE = {c.SAND: ICE}  # l'ombre du blanc, bleutée comme sur la neige
WOOD = {c.MUSTARD: WALNUT, c.CREAM: ICE}
LEAVES = {c.PINE: FIR}
POT = lambda light, dark: dict(pot={c.RUST: light}, pot_shade={c.BROWN: dark})
SHIRT = lambda light, dark, a, b: dict(top={a: light, b: dark}, top_shade={a: light, b: dark})
OWN = {
    "Le lion": dict(frame=WOOD, toilet_shade=ICE_SHADE),
    "Le panda": dict(ALL={c.RED: BRASS, c.WINE: BRASS_D}, wall={c.PINK: BORDEAUX}, floor={c.CREAM: CAMEL}, frame={c.CREAM: ICE}, art={c.RED: BORDEAUX}, toilet_shade=ICE_SHADE, head_shade=ICE_SHADE,
                     collar={c.MUSTARD: ICE}, collar_shade={c.OCHRE: ICE_D}) | SHIRT(ICE, ICE_D, c.MUSTARD, c.OCHRE) | POT(FIR, FIR_D),
    "La vache": dict(wall={c.PINK: ICE}, frame={c.MUSTARD: WALNUT}, toilet_shade={c.SAND: ICE_D}, paper={c.RED: FIR, c.WINE: FIR_D}) | SHIRT(BORDEAUX, BORDEAUX_D, c.JADE, c.PINE) | POT(WALNUT, CHOCOLATE),
    "La girafe": dict(wall={c.JADE: NIGHT}, frame=WOOD, toilet_shade=ICE_SHADE, roll=ICE_SHADE, leaves_low=LEAVES, leaves_top=LEAVES) | SHIRT(CAMEL, CAMEL_D, c.PINK, c.PINK_D),
    "Le singe": dict(frame=WOOD, toilet_shade=ICE_SHADE) | POT(BORDEAUX, BORDEAUX_D),
    "Le renard": dict(wall={c.PINK: SAGE}, floor={c.CREAM: SAND}, frame=WOOD, toilet_shade=ICE_SHADE, cheek_dark=ICE_SHADE, leaves_high={c.LEAF: FIR}, lapels={c.INK: NIGHT_D}) | SHIRT(NIGHT, NIGHT_D, c.PINE, c.INK),
    "Le dalmatien": dict(floor={c.CREAM: CAMEL}, frame=WOOD, toilet={c.WHITE: ICE}, toilet_shade={c.SAND: ICE_D}, legs_shade={c.SAND: ICE_D}, head_shade={c.SAND: ICE_D}, lens={c.JADE: ICE}) | POT(FIR, FIR_D),
    "La grenouille": dict(frame=WOOD, toilet_shade=ICE_SHADE, jabot_folds=ICE_SHADE, paper={c.JADE: NIGHT, c.PINE: NIGHT_D}) | POT(WALNUT, CHOCOLATE),
}


def recolour(drawing: str, own: dict[str, str]) -> str:
    colours = PALETTE | own
    return re.sub(r"#[0-9A-Fa-f]{6}", lambda m: colours[m[0]], drawing)


PARTS = {name: {k: recolour(d, OWN[name].get("ALL", {}) | OWN[name].get(k, {})) for k, d in parts.items()} for name, parts in c.PARTS.items()}
SERIES = {name: "".join(parts.values()) for name, parts in PARTS.items()}

if __name__ == "__main__":
    page = HERE / "ensemble-petit-coin-chalet.html"
    page.write_text((HERE / "ensemble-petit-coin.html").read_text(encoding="utf-8").split("<div class='g'>")[0].replace("1100px", "2160px").replace("repeat(2,", "repeat(4,") + "<div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="480">{d}</svg><b>{n}</b></div>' for n, d in SERIES.items()) + "</div>", encoding="utf-8")
    photograph(page, 2160, 1560)
