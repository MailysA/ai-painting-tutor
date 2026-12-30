"""Série « Au petit coin » : un animal très digne, assis aux toilettes. Version facile à peindre.
Écrit ensemble-petit-coin.png. Un mur uni, un sol uni, un cadre, une plante ; deux tons par forme, une dizaine de couleurs par tableau.
La première version, plus décorée, est dans petit_coin_detaille.py."""
import math

from commun import HERE, at, background, band, disc, line, mirror, oval, path, photograph

INK, CREAM, SAND, WHITE, SHADE = "#2A2A35", "#FBE6CB", "#E3C9A0", "#FFFDF6", "#D9CDB8"
RED, YELLOW, ORANGE, PINK, LEAF, GREEN = "#C9331C", "#F0B040", "#E8691F", "#F2A3AE", "#5B9A48", "#1C5B38"


def star(cx, cy, points, r1, r2, colour, turn=0, squash=1.0) -> str:
    """Une crinière : une grande étoile aux pointes larges."""
    dots = [(cx + (r1 if i % 2 == 0 else r2) * math.cos(math.radians(turn + i * 180 / points)), cy + squash * (r1 if i % 2 == 0 else r2) * math.sin(math.radians(turn + i * 180 / points))) for i in range(points * 2)]
    return path("M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in dots) + "z", colour)


def room(wall, floor, skirting) -> str:
    return background(wall) + band(0, 640, 600, 160, floor) + band(0, 622, 600, 20, skirting)


def frame(x, y, w, h, wood, inside) -> str:
    return band(x, y, w, h, wood) + band(x + 12, y + 12, w - 24, h - 24, CREAM) + inside


def plant(x, y, leaf, dark, pot, pot_dark, flip=1) -> str:
    """Six grandes feuilles et un pot uni."""
    def one(turn, size, colour):
        return at(0, -84, turn, path("M0,0 C34,-50 110,-52 172,0 C110,52 34,50 0,0z", colour) + line("M22,0 H140", CREAM, 4), size)
    leaves = "".join(one(t, s, c) for t, s, c in ((-158, .62, dark), (-22, .62, dark), (-128, .92, leaf), (-52, .92, leaf), (-90, 1.12, dark)))
    return at(x, y, 0, leaves + path("M-54,-96 H54 L42,0 H-42z", pot) + path("M22,-96 H54 L42,0 H16z", pot_dark) + band(-60, -108, 120, 20, pot, 5), flip, 1)


def toilet() -> str:
    return (band(186, 432, 228, 150, WHITE, 14) + band(372, 432, 42, 150, SHADE, 14) + path("M192,588 C194,650 238,660 244,752 H356 C362,660 406,650 408,588z", WHITE)
            + path("M350,588 C348,650 318,680 322,752 H356 C362,660 406,650 408,588z", SHADE) + oval(300, 588, 118, 22, WHITE) + line("M188,594 C214,618 386,618 412,594", SHADE, 7))


def roll(x, y) -> str:
    """Le papier, accroché au mur."""
    return band(x - 30, y - 24, 60, 50, WHITE, 6) + band(x - 30, y + 10, 34, 58, WHITE) + oval(x + 30, y, 11, 25, SHADE) + oval(x + 30, y, 4, 9, INK)


TORSO = "M206,566 C190,470 198,384 250,340 H350 C402,384 410,470 394,566z"
TORSO_SHADE = "M350,340 C402,384 410,470 394,566 H348 C372,490 368,400 318,340z"


def leg(x, colour, foot) -> str:
    return path(f"M{x - 50},604 C{x - 54},546 {x + 46},546 {x + 50},604 C{x + 50},640 {x + 34},660 {x + 32},738 H{x - 32} C{x - 34},660 {x - 50},640 {x - 50},604z", colour) + foot


def legs(colour, dark, foot) -> str:
    """Les deux jambes ; celle de droite a une bande d'ombre."""
    return leg(220, colour, "") + leg(380, colour, "") + "".join(path(f"M{x + 50},604 C{x + 50},640 {x + 34},660 {x + 32},738 H{x + 8} C{x + 8},670 {x + 24},620 {x + 20},562 C{x + 40},570 {x + 50},584 {x + 50},604z", dark) for x in (220, 380)) + foot(220) + foot(380)


def arms(colour, dark) -> str:
    return line("M226,388 C176,424 146,462 164,508", colour, 54) + line("M374,388 C424,424 454,462 436,508", dark, 54)


def pages(left, right, spine) -> str:
    """Un journal ou un livre ouvert, tenu à deux mains."""
    return path("M154,410 L300,436 V580 L154,554z", left) + path("M446,410 L300,436 V580 L446,554z", right) + line("M300,438 V578", spine, 6)


def rows(points, colour, w=6) -> str:
    return line(" ".join(f"M{x},{y} l{dx},{dy}" for x, y, dx, dy in points), colour, w)


# ---------------------------------------------------------------- le lion

def lion() -> str:
    WALL, GOLD, GOLD_D, MANE, MANE_D = "#1F5A5C", "#EDB45C", "#C98432", "#B5521D", "#6E2D16"
    savanna = disc(528, 334, 22, RED) + path("M486,392 V362 Q510,346 534,360 T570,356 V392z", ORANGE)
    paw = lambda x: oval(x - 2, 746, 48, 24, GOLD) + line(f"M{x - 16},748 v14 M{x + 10},748 v14", GOLD_D, 5)
    head = (star(300, 226, 15, 176, 126, MANE_D, 6) + star(300, 226, 15, 140, 100, MANE, 18) + mirror(disc(228, 146, 28, GOLD) + disc(228, 148, 15, MANE_D))
            + path("M300,132 C362,132 384,178 380,232 C376,290 344,320 300,320 C256,320 224,290 220,232 C216,178 238,132 300,132z", GOLD) + path("M340,138 C378,154 384,196 380,232 C376,290 344,320 300,320 C344,296 362,214 340,138z", GOLD_D)
            + path("M300,250 C342,250 356,274 348,298 C340,320 320,328 300,328 C280,328 260,320 252,298 C244,274 258,250 300,250z", CREAM)
            + mirror(path("M236,214 C250,198 272,200 284,218 C270,228 250,226 236,214z", WHITE) + disc(262, 214, 9, INK) + line("M234,196 Q258,182 284,200", MANE_D, 9))
            + path("M272,238 C284,232 316,232 328,238 C326,256 312,266 300,268 C288,266 274,256 272,238z", INK) + line("M300,268 V282 M272,290 Q286,302 300,284 Q314,302 328,290", INK, 6))
    bow = mirror(path("M300,366 C270,336 240,342 230,352 C226,370 228,388 236,400 C262,402 286,390 300,374z", RED)) + disc(300, 370, 17, "#8E2417")
    news = pages(CREAM, SAND, SHADE) + rows([(174, 436, 106, 19)], INK, 13) + rows([(174, 466 + 20 * i, 106, 19) for i in range(4)], "#A08A6C") + path("M326,466 L384,456 V506 L326,516z", RED) + rows([(326, 542, 96, -17), (404, 474, 20, -4), (404, 492, 20, -4)], "#A08A6C")
    return (room(WALL, SAND, "#143D42") + frame(474, 284, 108, 120, YELLOW, savanna) + plant(88, 760, LEAF, GREEN, ORANGE, "#B5521D") + roll(508, 560) + toilet() + path(TORSO, GOLD) + path(TORSO_SHADE, GOLD_D)
            + legs(GOLD, GOLD_D, paw) + head + bow + arms(GOLD, GOLD_D) + news + "".join(oval(x, 512, 27, 23, c) for x, c in ((166, GOLD), (434, GOLD))))


# ---------------------------------------------------------------- le panda

def panda() -> str:
    WALL, BLACK, GREY = "#E79A86", "#2A2A35", "#565663"
    sun = disc(516, 146, 22, RED) + path("M472,208 V186 Q494,166 516,180 T560,176 V208z", GREEN)
    foot = lambda x: oval(x, 736, 48, 34, BLACK) + oval(x, 746, 20, 14, PINK) + "".join(disc(x + d, 722 + abs(d) * .25, 7, PINK) for d in (-24, -8, 8, 24))
    head = (mirror(disc(204, 138, 40, BLACK) + disc(204, 138, 21, GREY)) + path("M300,112 C384,112 426,172 422,240 C418,316 362,352 300,352 C238,352 182,316 178,240 C174,172 216,112 300,112z", WHITE)
            + path("M362,124 C410,146 425,192 422,240 C418,316 362,352 300,352 C372,326 398,222 362,124z", SHADE)
            + mirror(path("M206,232 C206,196 246,180 270,206 C286,230 268,264 242,274 C218,280 206,256 206,232z", BLACK) + disc(246, 230, 13, WHITE) + disc(248, 230, 8, BLACK))
            + path("M276,268 C288,260 312,260 324,268 C322,284 310,292 300,294 C290,292 278,284 276,268z", BLACK) + line("M300,294 V306 M272,308 Q286,322 300,306 Q314,322 328,308", BLACK, 6)
            + mirror('<circle cx="242" cy="232" r="45" fill="none" stroke="' + YELLOW + '" stroke-width="8"/>' + line("M198,224 L180,216", YELLOW, 7)) + line("M286,226 Q300,216 314,226", YELLOW, 8))
    book = path("M144,404 L300,432 L456,404 V564 L300,592 L144,564z", "#8E2417") + pages(RED, RED, "#8E2417") + line("M226,532 V460", YELLOW, 7) + "".join(at(226, y, t, path("M0,0 C12,-14 30,-14 42,0 C30,12 12,12 0,0z", YELLOW)) for y, t in ((492, -28), (482, 200), (516, -20), (508, 200))) + rows([(338, 486, 72, -13), (338, 512, 48, -9)], YELLOW, 8)
    return (room(WALL, "#C68142", "#8A4028") + frame(460, 90, 112, 130, INK, sun) + plant(88, 760, LEAF, GREEN, "#1B4272", "#12305A") + roll(508, 560) + toilet() + path(TORSO, WHITE) + path(TORSO_SHADE, SHADE)
            + path("M212,440 C214,394 226,362 250,340 H350 C374,362 386,394 388,440z", BLACK) + legs(BLACK, GREY, foot) + head + arms(BLACK, BLACK) + book + "".join(oval(x, 512, 29, 25, BLACK) + line(f"M{x - 8},516 v12 M{x + 8},516 v12", GREY, 5) for x in (164, 436)))


# ---------------------------------------------------------------- la vache highland

def cow() -> str:
    WALL, FUR, FUR_D, FUR_L, HORN = "#8A4A5C", "#C8692C", "#94421B", "#EFA85A", "#EAD6B4"
    hills = band(66, 98, 96, 112, "#86B6CC") + path("M66,176 L100,130 L126,164 L140,148 L162,174 V210 H66z", GREEN) + disc(140, 118, 11, YELLOW)
    hoof = lambda x: path(f"M{x - 32},728 H{x + 32} L{x + 40},768 H{x - 40}z", INK) + line(f"M{x},740 V766", "#565663", 5)
    # le bas des jambes : trois grosses mèches
    tuft = lambda x: path(f"M{x - 40},690 L{x + 40},690 L{x + 42},748 L{x + 24},726 L{x + 14},756 L{x},728 L{x - 14},756 L{x - 24},726 L{x - 42},748z", FUR_L)
    head = (mirror(path("M238,170 C176,188 112,170 86,86 C82,64 88,52 96,46 C108,104 148,138 238,132z", HORN) + path("M86,86 C82,64 88,52 96,46 C100,66 106,82 114,94 L94,106z", INK) + path("M230,196 C190,172 146,184 124,216 C158,244 206,238 238,222z", FUR_D) + path("M214,204 C186,192 162,200 146,214 C170,226 196,226 220,216z", PINK))
            + path("M300,136 C362,136 382,184 372,240 C364,284 354,306 352,330 H248 C246,306 236,284 228,240 C218,184 238,136 300,136z", FUR) + path("M346,150 C382,180 378,216 372,240 C364,284 354,306 352,330 H318 C340,280 350,220 346,150z", FUR_D)
            + mirror(disc(252, 252, 13, INK) + disc(256, 247, 4, WHITE)) + path("M300,296 C346,296 366,318 362,346 C356,376 326,384 300,384 C274,384 244,376 238,346 C234,318 254,296 300,296z", PINK) + path("M344,308 C364,322 364,336 362,346 C356,376 326,384 300,384 C340,366 356,340 344,308z", "#D77C86") + mirror(oval(270, 336, 13, 9, "#8E2417")) + line("M274,364 Q300,374 326,364", "#8E2417", 6)
            + path("M300,112 C352,112 376,142 372,178 L380,226 L354,204 L346,246 L324,212 L308,262 L288,212 L266,250 L254,206 L222,228 L230,176 C226,142 248,112 300,112z", FUR_L) + line("M300,128 V214 M268,134 L262,204 M332,134 L338,202", FUR, 7))
    chest = path("M236,384 L364,384 L352,428 L332,408 L318,440 L300,412 L282,440 L268,408 L248,428z", FUR_L)
    mag = pages(PINK, CREAM, SHADE) + rows([(174, 440, 106, 19)], "#8E2417", 15) + at(228, 516, 0, "".join(at(0, 0, t, oval(0, -20, 11, 17, WHITE)) for t in range(0, 360, 60)) + disc(0, 0, 11, YELLOW)) + rows([(322, 466 + 22 * i, 100, -18) for i in range(5)], "#A08A6C")
    return (room(WALL, SAND, "#5A2838") + frame(54, 86, 120, 136, YELLOW, hills) + plant(514, 760, LEAF, GREEN, CREAM, SHADE, -1) + roll(92, 560) + toilet() + path(TORSO, FUR) + path(TORSO_SHADE, FUR_D)
            + legs(FUR, FUR_D, lambda x: hoof(x) + tuft(x)) + chest + head + arms(FUR, FUR_D) + mag + "".join(path(f"M{x - 25},494 H{x + 25} L{x + 21},536 H{x - 21}z", INK) + line(f"M{x},500 V534", "#565663", 5) for x in (168, 432)))


# ---------------------------------------------------------------- la girafe

def giraffe() -> str:
    WALL, FUR, FUR_D, SPOT = "#5E7F4B", "#F3CE86", "#D9A555", "#A4582A"
    branch = line("M104,216 V126", GREEN, 6) + "".join(at(104, y, t, path("M0,0 C12,-15 30,-15 42,0 C30,13 12,13 0,0z", c)) for y, t, c in ((202, -30, LEAF), (202, 210, GREEN), (166, -30, GREEN), (166, 210, LEAF)))
    patch = lambda x, y, s=1, t=0: at(x, y, t, path("M-17,-10 L2,-18 L18,-6 L13,14 L-8,17z", SPOT), s)
    hoof = lambda x: path(f"M{x - 32},728 H{x + 32} L{x + 38},768 H{x - 38}z", SPOT) + line(f"M{x},740 V766", INK, 5)
    neck = path("M222,410 C262,360 266,290 258,220 H342 C334,290 338,360 378,410z", FUR) + path("M342,220 C334,290 338,360 378,410 H312 C318,330 318,270 312,220z", FUR_D)
    neck += "".join(patch(*p) for p in ((284, 316, .9, 0), (318, 300, .9, 40), (290, 356, 1, 60), (322, 344, .9, 10)))
    head = (mirror(path("M250,142 C212,102 170,106 146,124 C162,164 208,174 252,168z", FUR_D) + path("M236,142 C208,122 184,122 166,130 C182,152 210,158 238,156z", PINK) + line("M272,104 L264,58", FUR_D, 17) + disc(263, 48, 15, SPOT))
            + path("M300,80 C352,80 366,118 358,158 C352,194 342,208 344,234 C346,276 326,294 300,294 C274,294 254,276 256,234 C258,208 248,194 242,158 C234,118 248,80 300,80z", FUR) + path("M336,90 C366,112 362,138 358,158 C352,194 342,208 344,234 C346,276 326,294 300,294 C334,264 316,220 328,176 C336,142 342,116 336,90z", FUR_D)
            + patch(300, 106, 1.1, 10) + patch(282, 196, .75) + patch(318, 196, .75, 50) + path("M300,226 C330,226 344,242 340,262 C334,284 318,292 300,292 C282,292 266,284 260,262 C256,242 270,226 300,226z", CREAM) + mirror(oval(282, 248, 7, 5, SPOT)) + line("M276,270 Q300,284 324,270", SPOT, 6)
            + mirror(path("M230,136 C248,126 282,130 296,140 C296,172 280,186 262,184 C242,182 230,164 230,136z", INK) + line("M248,146 L260,142", WHITE, 7)) + line("M290,144 H310", INK, 8))
    scarf = path("M246,362 C280,382 320,382 354,362 L360,398 C322,420 278,420 240,398z", RED)
    paper = path("M154,440 H446 V566 H346 V716 L330,704 L314,718 L298,704 L282,718 L268,704 L254,716 V566 H154z", CREAM) + path("M318,566 H346 V716 L330,704 L318,714z", SHADE) + band(146, 424, 308, 32, WHITE, 16) + oval(442, 440, 13, 16, SHADE) + oval(442, 440, 5, 7, INK)
    paper += rows([(200, 482, 200, 0), (200, 504, 200, 0), (200, 526, 130, 0), (274, 596, 36, 0), (274, 618, 36, 0), (274, 640, 36, 0)], "#A08A6C")
    return (room(WALL, SAND, "#32462F") + frame(42, 94, 124, 142, YELLOW, branch) + plant(90, 760, LEAF, GREEN, RED, "#8E2417") + frame(446, 150, 108, 108, INK, disc(500, 194, 20, ORANGE) + band(458, 216, 84, 30, SPOT)) + roll(508, 560) + toilet() + path(TORSO, FUR) + path(TORSO_SHADE, FUR_D)
            + legs(FUR, FUR_D, hoof) + "".join(patch(*p) for p in ((200, 610, 1.1, 0), (232, 646, .95, 40), (212, 690, .85, 10), (362, 612, 1.1, 30), (390, 652, .95, 0), (372, 694, .85, 50), (236, 398, .9, 20), (364, 398, .9, 70)))
            + neck + head + scarf + arms(FUR, FUR_D) + "".join(patch(*p) for p in ((186, 434, .95, 20), (158, 476, .85, 50), (414, 434, .95, 0), (442, 476, .85, 40))) + paper + "".join(path(f"M{x - 25},494 H{x + 25} L{x + 21},536 H{x - 21}z", SPOT) + line(f"M{x},500 V534", INK, 5) for x in (164, 436)))


SERIES = {"Le lion": lion(), "Le panda": panda(), "La vache": cow(), "La girafe": giraffe()}

if __name__ == "__main__":
    page = HERE / "ensemble-petit-coin.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Au petit coin</title><style>body{margin:0;width:1100px;background:#E6E3DE;font-family:Didot,Georgia,serif;color:#2A2A35;text-align:center}svg{display:block;border-radius:2px;box-shadow:2px 3px 4px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0 0 30px;padding-top:30px}.g{display:grid;grid-template-columns:repeat(2,480px);gap:34px 44px;justify-content:center}b{display:block;font-weight:400;font-size:24px;margin-top:16px}</style>"
                    "<h1>Au petit coin</h1><div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="480">{d}</svg><b>{n}</b></div>' for n, d in SERIES.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1560)
