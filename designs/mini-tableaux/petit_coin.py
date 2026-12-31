"""Série « Au petit coin » : un animal très digne, assis aux toilettes. Version facile à peindre.
Écrit ensemble-petit-coin.png. Un mur uni, un sol uni, un cadre, une plante ; deux tons par forme, une dizaine de couleurs par tableau.
La première version, plus décorée, est dans petit_coin_detaille.py."""
import math

from commun import HERE, at, background, band, disc, line, mirror, oval, path, photograph

INK, CREAM, SAND, WHITE = "#2A2A35", "#FBE6CB", "#E3C9A0", "#FFFDF6"
RED, YELLOW, PINK, LEAF, GREEN = "#C9331C", "#F0B040", "#F2A3AE", "#5B9A48", "#1C5B38"


def star(cx, cy, points, r1, r2, colour, turn=0, squash=1.0) -> str:
    """Une crinière : une grande étoile aux pointes larges."""
    dots = [(cx + (r1 if i % 2 == 0 else r2) * math.cos(math.radians(turn + i * 180 / points)), cy + squash * (r1 if i % 2 == 0 else r2) * math.sin(math.radians(turn + i * 180 / points))) for i in range(points * 2)]
    return path("M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in dots) + "z", colour)


def frame(x, y, w, h, wood) -> str:
    return band(x, y, w, h, wood) + band(x + 12, y + 12, w - 24, h - 24, CREAM)


def leaves(x, y) -> tuple[str, str, str]:
    """Cinq grandes feuilles : les foncées, les claires, puis les nervures. La grande du milieu passe devant."""
    def one(turn, size, inside):
        return at(x, y - 84, turn, inside, size)
    shape = "M0,0 C34,-50 110,-52 172,0 C110,52 34,50 0,0z"
    low, high, top = ((-158, .62), (-22, .62)), ((-128, .92), (-52, .92)), ((-90, 1.12),)
    paint = lambda group, colour: "".join(one(t, z, path(shape, colour)) for t, z in group)
    return paint(low, GREEN), paint(high, LEAF), paint(top, GREEN) + "".join(one(t, z, line("M22,0 H140", CREAM, 4)) for t, z in low + high + top)


def pot(x, y, colour, dark) -> tuple[str, str]:
    return at(x, y, 0, path("M-54,-96 H54 L42,0 H-42z", colour) + band(-60, -108, 120, 20, colour, 5)), at(x, y, 0, path("M22,-88 H53 L42,0 H16z", dark))


def toilet() -> tuple[str, str]:
    return (band(186, 432, 228, 150, WHITE, 14) + path("M192,588 C194,650 238,660 244,752 H356 C362,660 406,650 408,588z", WHITE) + oval(300, 588, 118, 22, WHITE),
            band(376, 440, 38, 136, SAND, 10) + path("M350,606 C348,650 318,680 322,752 H356 C362,660 406,650 408,594 C392,602 372,606 350,606z", SAND) + line("M188,594 C214,618 386,618 412,594", SAND, 7))


def roll(x, y) -> str:
    """Le papier, accroché au mur."""
    return band(x - 30, y - 24, 60, 50, WHITE, 6) + band(x - 30, y + 10, 34, 58, WHITE) + oval(x + 30, y, 11, 25, SAND) + oval(x + 30, y, 4, 9, INK)


def background_parts(wall, floor, skirting, wood, frame_at, art, plant_at, pot_colours, roll_at) -> dict[str, str]:
    """Tout ce qui est derrière l'animal, dans l'ordre où on le peint."""
    low, high, top = leaves(*plant_at)
    pot_, pot_shade = pot(*plant_at, *pot_colours)
    white, shade = toilet()
    return dict(wall=background(wall), floor=band(0, 640, 600, 160, floor), skirting=band(0, 622, 600, 20, skirting), frame=frame(*frame_at, wood), art=art,
                toilet=white + roll(*roll_at).split("<ellipse")[0], toilet_shade=shade + "<ellipse" + "<ellipse".join(roll(*roll_at).split("<ellipse")[1:]),
                leaves_low=low, leaves_high=high, leaves_top=top, pot=pot_, pot_shade=pot_shade)


TORSO = "M206,566 C190,470 198,384 250,340 H350 C402,384 410,470 394,566z"
TORSO_SHADE = "M350,340 C402,384 410,470 394,566 H348 C372,490 368,400 318,340z"


def legs(colour) -> str:
    return "".join(path(f"M{x - 50},604 C{x - 54},546 {x + 46},546 {x + 50},604 C{x + 50},640 {x + 34},660 {x + 32},738 H{x - 32} C{x - 34},660 {x - 50},640 {x - 50},604z", colour) for x in (220, 380))


def legs_shade(dark) -> str:
    return "".join(path(f"M{x + 50},604 C{x + 50},640 {x + 34},660 {x + 32},738 H{x + 8} C{x + 8},670 {x + 24},620 {x + 20},562 C{x + 40},570 {x + 50},584 {x + 50},604z", dark) for x in (220, 380))


def both(thing) -> str:
    return thing(220) + thing(380)


def arms(colour, dark) -> tuple[str, str]:
    return line("M226,388 C176,424 146,462 164,508", colour, 54), line("M374,388 C424,424 454,462 436,508", dark, 54)


def hooves(colour, slit) -> str:
    return "".join(path(f"M{x - 25},494 H{x + 25} L{x + 21},536 H{x - 21}z", colour) + line(f"M{x},500 V534", slit, 5) for x in (166, 434))


def pages(left, right, spine) -> str:
    """Un journal ou un livre ouvert, tenu à deux mains."""
    return path("M154,410 L300,436 V580 L154,554z", left) + path("M446,410 L300,436 V580 L446,554z", right) + line("M300,438 V578", spine, 6)


def rows(points, colour, w=6) -> str:
    return line(" ".join(f"M{x},{y} l{dx},{dy}" for x, y, dx, dy in points), colour, w)


# ---------------------------------------------------------------- le lion

GOLD, GOLD_D, MANE, MANE_D = "#EDB45C", "#C98432", "#B5521D", "#6E2D16"
TEAL = "#3F8F8C"


def lion() -> dict[str, str]:
    art = disc(528, 334, 22, RED) + path("M486,392 V362 Q510,346 534,360 T570,356 V392z", MANE)
    left, right = arms(GOLD, GOLD_D)
    return background_parts(TEAL, CREAM, MANE_D, GOLD, (474, 284, 108, 120), art, (88, 760), (RED, MANE_D), (508, 560)) | dict(
        body=path(TORSO, GOLD) + legs(GOLD) + both(lambda x: oval(x - 2, 746, 48, 24, GOLD)), body_shade=path(TORSO_SHADE, GOLD_D) + legs_shade(GOLD_D).replace("738", "728") + both(lambda x: line(f"M{x - 16},748 v14 M{x + 10},748 v14", GOLD_D, 5)),
        mane_dark=star(300, 226, 15, 176, 126, MANE_D, 6), mane=star(300, 226, 15, 140, 100, MANE, 18),
        ears=mirror(disc(228, 146, 28, GOLD)), ears_in=mirror(disc(228, 148, 15, MANE_D)), head=path("M300,132 C362,132 384,178 380,232 C376,290 344,320 300,320 C256,320 224,290 220,232 C216,178 238,132 300,132z", GOLD),
        head_shade=path("M340,138 C378,154 384,196 380,232 C376,290 344,320 300,320 C344,296 362,214 340,138z", GOLD_D),
        muzzle=path("M300,250 C342,250 356,274 348,298 C340,320 320,328 300,328 C280,328 260,320 252,298 C244,274 258,250 300,250z", CREAM),
        nose=path("M272,238 C284,232 316,232 328,238 C326,256 312,266 300,268 C288,266 274,256 272,238z", INK) + line("M300,268 V282 M272,290 Q286,302 300,284 Q314,302 328,290", INK, 6),
        eyes=mirror(path("M236,214 C250,198 272,200 284,218 C270,228 250,226 236,214z", WHITE)), pupils=mirror(disc(262, 214, 9, INK)), brows=mirror(line("M234,196 Q258,182 284,200", MANE_D, 9)),
        bow=mirror(path("M300,366 C270,336 240,342 230,352 C226,370 228,388 236,400 C262,402 286,390 300,374z", RED)), knot=disc(300, 370, 17, MANE_D),
        arm_left=left, arm_right=right, paper=pages(CREAM, SAND, GOLD_D),
        print=rows([(174, 436, 106, 19)], INK, 13) + path("M326,466 L384,456 V506 L326,516z", RED), lines=rows([(174, 466 + 20 * i, 106, 19) for i in range(4)] + [(326, 542, 96, -17), (404, 474, 20, -4), (404, 492, 20, -4)], GOLD_D),
        hands="".join(oval(x, 512, 27, 23, GOLD) for x in (166, 434)))


# ---------------------------------------------------------------- le panda

SALMON, CARAMEL, GREY, BRICK = "#E79A86", "#C68142", "#565663", "#8E2417"


def panda() -> dict[str, str]:
    art = disc(516, 146, 22, RED) + path("M472,208 V186 Q494,166 516,180 T560,176 V208z", GREEN)
    return background_parts(SALMON, CARAMEL, BRICK, INK, (460, 90, 112, 130), art, (88, 760), (RED, BRICK), (508, 560)) | dict(
        body=path(TORSO, INK) + "".join(arms(INK, INK)) + legs(INK) + both(lambda x: oval(x, 736, 48, 34, INK)), body_shade=legs_shade(GREY).replace("738", "706"),
        pads=both(lambda x: oval(x, 746, 20, 14, SALMON) + "".join(disc(x + d, 722 + abs(d) * .25, 7, SALMON) for d in (-24, -8, 8, 24))),
        ears=mirror(disc(204, 138, 40, INK)), ears_in=mirror(disc(204, 138, 21, GREY)),
        head=path("M300,112 C384,112 426,172 422,240 C418,316 362,352 300,352 C238,352 182,316 178,240 C174,172 216,112 300,112z", WHITE), head_shade=path("M362,124 C410,146 425,192 422,240 C418,316 362,352 300,352 C372,326 398,222 362,124z", SAND),
        patches=mirror(path("M206,232 C206,196 246,180 270,206 C286,230 268,264 242,274 C218,280 206,256 206,232z", INK)), nose=path("M276,268 C288,260 312,260 324,268 C322,284 310,292 300,294 C290,292 278,284 276,268z", INK) + line("M300,294 V306 M272,308 Q286,322 300,306 Q314,322 328,308", INK, 6),
        eyes=mirror(disc(246, 230, 13, WHITE)), pupils=mirror(disc(248, 230, 8, INK)),
        glasses=mirror(f'<circle cx="242" cy="232" r="45" fill="none" stroke="{YELLOW}" stroke-width="8"/>' + line("M198,224 L180,216", YELLOW, 7)) + line("M286,226 Q300,216 314,226", YELLOW, 8),
        cover=path("M144,404 L300,432 L456,404 V564 L300,592 L144,564z", BRICK), paper=pages(RED, RED, BRICK),
        print=line("M226,532 V460", YELLOW, 7) + "".join(at(226, y, t, path("M0,0 C12,-14 30,-14 42,0 C30,12 12,12 0,0z", YELLOW)) for y, t in ((492, -28), (482, 200), (516, -20), (508, 200))) + rows([(338, 486, 72, -13), (338, 512, 48, -9)], YELLOW, 8),
        hands="".join(oval(x, 512, 29, 25, INK) for x in (164, 436)), fingers="".join(line(f"M{x - 8},516 v12 M{x + 8},516 v12", GREY, 5) for x in (164, 436)))


# ---------------------------------------------------------------- la vache highland

PLUM, FUR, FUR_D, FUR_L = "#A65C6E", "#C8692C", "#94421B", "#EFA85A"


def cow() -> dict[str, str]:
    art = path("M66,210 V176 L100,130 L126,164 L140,148 L162,174 V210z", GREEN) + disc(140, 120, 11, RED)
    left, right = arms(FUR, FUR_D)
    tuft = lambda x: path(f"M{x - 38},690 L{x + 38},690 L{x + 42},748 L{x + 24},726 L{x + 14},756 L{x},728 L{x - 14},756 L{x - 24},726 L{x - 42},748z", FUR_L)
    return background_parts(PLUM, CREAM, FUR_D, YELLOW, (54, 86, 120, 136), art, (514, 760), (RED, FUR_D), (92, 560)) | dict(
        body=path(TORSO, FUR) + legs(FUR), body_shade=path(TORSO_SHADE, FUR_D) + legs_shade(FUR_D), hooves_low=both(lambda x: path(f"M{x - 32},728 H{x + 32} L{x + 40},768 H{x - 40}z", INK)), tufts=both(tuft) + path("M236,384 L364,384 L352,428 L332,408 L318,440 L300,412 L282,440 L268,408 L248,428z", FUR_L),
        horns=mirror(path("M238,170 C176,188 112,170 86,86 C82,64 88,52 96,46 C108,104 148,138 238,132z", SAND)), tips=mirror(path("M86,86 C82,64 88,52 96,46 C100,66 106,82 114,94 L94,106z", INK)),
        ears=mirror(path("M230,196 C190,172 146,184 124,216 C158,244 206,238 238,222z", FUR_D)), ears_in=mirror(path("M214,204 C186,192 162,200 146,214 C170,226 196,226 220,216z", PINK)),
        head=path("M300,136 C362,136 382,184 372,240 C364,284 354,306 352,330 H248 C246,306 236,284 228,240 C218,184 238,136 300,136z", FUR), head_shade=path("M346,150 C382,180 378,216 372,240 C364,284 354,306 352,330 H318 C340,280 350,220 346,150z", FUR_D),
        muzzle=path("M300,296 C346,296 366,318 362,346 C356,376 326,384 300,384 C274,384 244,376 238,346 C234,318 254,296 300,296z", PINK),
        nose=mirror(oval(270, 336, 13, 9, FUR_D)) + line("M274,364 Q300,374 326,364", FUR_D, 6), eyes=mirror(disc(252, 256, 13, INK) + disc(256, 251, 4, WHITE)),
        fringe=path("M300,112 C352,112 376,142 372,178 L380,226 L354,204 L346,240 L324,212 L308,262 L288,212 L266,240 L254,206 L222,228 L230,176 C226,142 248,112 300,112z", FUR_L), locks=line("M300,128 V214 M268,134 L262,204 M332,134 L338,202", FUR, 7),
        arm_left=left, arm_right=right, paper=pages(PINK, CREAM, FUR_D), print=rows([(174, 440, 106, 19)], FUR_D, 15) + rows([(322, 466 + 22 * i, 100, -18) for i in range(5)], FUR_D),
        flower=at(228, 516, 0, "".join(at(0, 0, t, oval(0, -20, 11, 17, WHITE)) for t in range(0, 360, 60)) + disc(0, 0, 11, YELLOW)), hands=hooves(INK, FUR_D))


# ---------------------------------------------------------------- la girafe

MOSS, STRAW, STRAW_D, SPOT = "#6E9358", "#F3CE86", "#D9A555", "#A4582A"


def giraffe() -> dict[str, str]:
    art = line("M104,216 V126", GREEN, 6) + "".join(at(104, y, t, path("M0,0 C12,-15 30,-15 42,0 C30,13 12,13 0,0z", c)) for y, t, c in ((202, -30, LEAF), (202, 210, GREEN), (166, -30, GREEN), (166, 210, LEAF)))
    patch = lambda x, y, s=1, t=0: at(x, y, t, path("M-17,-10 L2,-18 L18,-6 L13,14 L-8,17z", SPOT), s)
    left, right = arms(STRAW, STRAW_D)
    many = lambda *all_: "".join(patch(*p) for p in all_)
    return background_parts(MOSS, CREAM, GREEN, STRAW_D, (42, 94, 124, 142), art, (90, 760), (RED, SPOT), (508, 560)) | dict(
        body=path(TORSO, STRAW) + legs(STRAW) + path("M222,410 C262,360 266,290 258,220 H342 C334,290 338,360 378,410z", STRAW),
        body_shade=path(TORSO_SHADE, STRAW_D) + legs_shade(STRAW_D) + path("M342,220 C334,290 338,360 378,410 H312 C318,330 318,270 312,220z", STRAW_D), hooves_low=both(lambda x: path(f"M{x - 32},728 H{x + 32} L{x + 38},768 H{x - 38}z", SPOT)),
        horns=mirror(line("M272,104 L264,58", STRAW_D, 17)), tips=mirror(disc(263, 48, 15, SPOT)), ears=mirror(path("M250,142 C212,102 170,106 146,124 C162,164 208,174 252,168z", STRAW_D)), ears_in=mirror(path("M236,142 C208,122 184,122 166,130 C182,152 210,158 238,156z", CREAM)),
        head=path("M300,80 C352,80 366,118 358,158 C352,194 342,208 344,234 C346,276 326,294 300,294 C274,294 254,276 256,234 C258,208 248,194 242,158 C234,118 248,80 300,80z", STRAW),
        head_shade=path("M336,90 C366,112 362,138 358,158 C352,194 342,208 344,234 C346,276 326,294 300,294 C334,264 316,220 328,176 C336,142 342,116 336,90z", STRAW_D),
        muzzle=path("M300,226 C330,226 344,242 340,262 C334,284 318,292 300,292 C282,292 266,284 260,262 C256,242 270,226 300,226z", CREAM), nose=mirror(oval(282, 248, 7, 5, SPOT)) + line("M276,270 Q300,284 324,270", SPOT, 6),
        scarf=path("M246,362 C280,382 320,382 354,362 L360,398 C322,420 278,420 240,398z", RED), arm_left=left, arm_right=right,
        spots=many((300, 106, 1.1, 10), (282, 196, .75), (318, 196, .75, 50), (284, 316, .9, 0), (318, 300, .9, 40), (290, 352, 1, 60), (322, 340, .9, 10), (200, 610, 1.1, 0), (232, 646, .95, 40), (212, 690, .85, 10), (362, 612, 1.1, 30), (390, 652, .95, 0), (372, 694, .85, 50), (190, 432, .95, 20), (410, 432, .95, 0)),
        glasses=mirror(path("M230,136 C248,126 282,130 296,140 C296,172 280,186 262,184 C242,182 230,164 230,136z", INK)) + line("M290,144 H310", INK, 8), glints=mirror(line("M248,146 L260,142", WHITE, 7)),
        paper=path("M154,440 H446 V566 H346 V716 L330,704 L314,718 L298,704 L282,718 L268,704 L254,716 V566 H154z", CREAM), roll=band(146, 424, 308, 32, WHITE, 16) + oval(442, 440, 13, 16, SAND) + oval(442, 440, 5, 7, INK) + path("M322,566 H346 V716 L330,704 L322,711z", SAND),
        print=rows([(200, 482, 200, 0), (200, 504, 200, 0), (200, 526, 130, 0), (274, 596, 36, 0), (274, 618, 36, 0), (274, 640, 36, 0)], STRAW_D), hands=hooves(SPOT, INK))


PARTS = {"Le lion": lion(), "Le panda": panda(), "La vache": cow(), "La girafe": giraffe()}
SERIES = {name: "".join(parts.values()) for name, parts in PARTS.items()}

if __name__ == "__main__":
    page = HERE / "ensemble-petit-coin.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Au petit coin</title><style>body{margin:0;width:1100px;background:#E6E3DE;font-family:Didot,Georgia,serif;color:#2A2A35;text-align:center}svg{display:block;border-radius:2px;box-shadow:2px 3px 4px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0 0 30px;padding-top:30px}.g{display:grid;grid-template-columns:repeat(2,480px);gap:34px 44px;justify-content:center}b{display:block;font-weight:400;font-size:24px;margin-top:16px}</style>"
                    "<h1>Au petit coin</h1><div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="480">{d}</svg><b>{n}</b></div>' for n, d in SERIES.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1560)
