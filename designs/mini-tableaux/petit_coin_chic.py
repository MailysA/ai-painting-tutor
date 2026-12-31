"""Série « Au petit coin », version chic : une seule palette pour toute la série, des animaux habillés, l'air calme, jamais de sourire.
Écrit ensemble-petit-coin-chic.png. Même décor facile que petit_coin.py : mur uni, sol uni, un cadre, une plante."""
from commun import HERE, at, band, disc, line, mirror, oval, path, photograph
from petit_coin import background_parts, both, hooves, legs, legs_shade
import petit_coin as p

INK, CREAM, SAND, WHITE = p.INK, p.CREAM, p.SAND, p.WHITE
PINK, PINK_D, JADE, PINE, LEAF = "#F2B5A3", "#D98A7B", "#3E7F73", "#1C4F43", "#8DB36B"
MUSTARD, OCHRE, RED, WINE, RUST, BROWN = "#EDB045", "#C98432", "#C9331C", "#8E2417", "#B9541F", "#6E2D16"
p.LEAF, p.GREEN = LEAF, PINE  # les feuilles prennent les verts de la série
DOWN = 22  # la lecture est tenue un peu plus bas, pour montrer la tenue


def down(inside: str) -> str:
    return at(0, DOWN, 0, inside)


def up(dy: float, parts: dict[str, str]) -> dict[str, str]:
    return {k: at(0, -dy, 0, v) for k, v in parts.items()}


def scene(wall, frame_at, art, left=True) -> dict[str, str]:
    return background_parts(wall, CREAM, BROWN, MUSTARD, frame_at, art, (88 if left else 512, 760), (RUST, BROWN), (508 if left else 92, 560))


def clothes(colour, dark) -> dict[str, str]:
    """Le haut : épaules tombantes et manches d'une seule couleur, l'ombre à droite, un pli de chaque côté."""
    top = path("M252,338 C190,350 140,410 134,500 C134,540 158,560 190,556 L206,566 H394 L410,556 C442,560 466,540 466,500 C460,410 410,350 348,338z", colour)
    return dict(top=top, top_shade=path("M348,338 C410,350 460,410 466,500 C466,540 442,560 410,556 L420,500 C424,430 396,372 340,338z", dark) + line("M206,420 C196,436 190,456 188,480", dark, 7))


def pages(left, right) -> str:
    """Un journal ou un livre ouvert : une page claire, une page dans l'ombre, rien d'autre."""
    return down(path("M154,410 L300,436 V580 L154,554z", left) + path("M446,410 L300,436 V580 L446,554z", right))


def eyes(y, x=256, r=25, lid=BROWN, pupil=INK) -> dict[str, str]:
    """Un regard calme et attentif : l'œil bien ouvert, une paupière en arc, un petit reflet."""
    arch = f"M{x - r},{y + 5} Q{x},{y - 15} {x + r},{y + 5}"
    return dict(eyes=mirror(path(f"{arch} A{r},{r * .92:.0f} 0 0 1 {x - r},{y + 5}z", WHITE)), pupils=mirror(disc(x + 2, y + 9, r * .54, pupil)) + "".join(disc(cx, y + 5, r * .17, WHITE) for cx in (x + 5, 601 - x)), lids=mirror(line(arch, lid, 8)))


def hill(x, y) -> str:
    """Soleil et colline : le même petit tableau dans les quatre tableaux."""
    return disc(x + 50, y + 48, 19, RED) + path(f"M{x + 12},{y + 104} V{y + 78} Q{x + 34},{y + 58} {x + 56},{y + 74} T{x + 88},{y + 68} V{y + 104}z", JADE)


def lion():
    lock = path("M20,-34 C70,-46 128,-34 176,0 C128,34 70,46 20,34z", BROWN)
    ring = lambda n, turn, size, colour: "".join(at(300, 226, turn + i * 360 / n, lock.replace(BROWN, colour), size) for i in range(n))
    return scene(JADE, (484, 300, 100, 116), hill(484, 300)) | dict(legs=legs(MUSTARD) + both(lambda x: oval(x - 2, 746, 48, 24, MUSTARD)), legs_shade=legs_shade(OCHRE).replace("738", "728") + both(lambda x: line(f"M{x - 16},748 v14 M{x + 10},748 v14", OCHRE, 5))) | clothes(RED, WINE) | dict(
        shirt=path("M252,338 H348 L300,470z", WHITE), lapels=mirror(path("M256,338 L226,356 L214,412 L240,410 L240,430 L300,486 L300,466z", INK))) | up(30, dict(
        mane_dark=ring(13, 13, 1, BROWN), mane=ring(13, 27, .8, RUST),
        ears=mirror(disc(226, 142, 27, MUSTARD)), ears_in=mirror(disc(226, 144, 14, BROWN)), head=path("M300,128 C362,128 384,176 380,232 C376,290 344,320 300,320 C256,320 224,290 220,232 C216,176 238,128 300,128z", MUSTARD),
        head_shade=path("M340,134 C378,150 384,196 380,232 C376,290 344,320 300,320 C344,296 362,214 340,134z", OCHRE),
        muzzle=path("M300,256 C340,256 356,276 350,300 C342,322 322,330 300,330 C278,330 258,322 250,300 C244,276 260,256 300,256z", CREAM), nose=path("M268,240 C284,234 316,234 332,240 C330,260 314,272 300,274 C286,272 270,260 268,240z", INK) + line("M300,274 V296 M280,302 H320", INK, 6)) | eyes(208)) | dict(
        bow=mirror(path("M300,376 C274,350 250,348 238,356 C232,374 234,390 242,404 C264,408 284,398 300,384z", MUSTARD)), knot=disc(300, 380, 13, OCHRE),
        paper=pages(CREAM, SAND),
        hands=mirror(oval(166, 534, 28, 24, MUSTARD)))


def panda():
    return scene(PINK, (478, 150, 100, 116), hill(478, 150)) | dict(legs=legs(INK) + both(lambda x: oval(x, 736, 48, 34, INK)), legs_shade=legs_shade("#565663").replace("738", "706"),
        pads=both(lambda x: oval(x, 746, 20, 14, PINK) + "".join(disc(x + d, 722 + abs(d) * .25, 7, PINK) for d in (-24, -8, 8, 24)))) | clothes(MUSTARD, OCHRE) | dict(
        ears=mirror(disc(202, 134, 38, INK)), head=path("M300,96 C384,96 424,156 420,220 C416,294 362,328 300,328 C238,328 184,294 180,220 C176,156 216,96 300,96z", WHITE), head_shade=path("M362,108 C410,130 423,176 420,220 C416,294 362,328 300,328 C372,302 398,206 362,108z", SAND),
        collar=band(238, 320, 124, 30, MUSTARD, 15) + band(230, 344, 140, 34, MUSTARD, 17), collar_shade=line("M250,349 H350", OCHRE, 6),
        patches=mirror(path("M204,216 C204,180 246,164 270,190 C286,214 268,248 242,258 C218,264 204,240 204,216z", INK)), nose=path("M274,254 C288,246 312,246 326,254 C324,270 310,280 300,282 C290,280 276,270 274,254z", INK) + line("M300,282 V300", INK, 6)) | {k: v for k, v in eyes(207, 243, 20).items() if k != "lids"} | dict(
        glasses=mirror(f'<circle cx="242" cy="216" r="46" fill="none" stroke="{RED}" stroke-width="9"/>') + line("M287,208 Q300,200 313,208", RED, 9),
        beret=path("M180,128 C156,84 214,40 306,38 C396,36 452,66 440,104 C430,130 372,116 304,118 C244,120 206,146 180,128z", RED) + line("M308,40 Q306,28 316,20", RED, 11), beret_shade=path("M372,46 C424,56 448,78 440,104 C432,126 390,117 344,117 C392,104 400,72 372,46z", WINE),
        paper=pages(JADE, PINE),
        hands=mirror(oval(164, 534, 29, 25, INK)))


def cow():
    tuft = lambda x: path(f"M{x - 38},690 L{x + 38},690 L{x + 42},748 L{x + 24},726 L{x + 14},756 L{x},728 L{x - 14},756 L{x - 24},726 L{x - 42},748z", MUSTARD)
    pearls = [(226, 352), (236, 374), (252, 392), (274, 404), (300, 408), (326, 404), (348, 392), (364, 374), (374, 352)]
    return scene(PINK, (22, 290, 100, 116), hill(22, 290), left=False) | dict(legs=legs(RUST), legs_shade=legs_shade(BROWN), hooves_low=both(lambda x: path(f"M{x - 32},728 H{x + 32} L{x + 40},768 H{x - 40}z", INK)), tufts=both(tuft)) | clothes(JADE, PINE) | dict(
        neckline=path("M244,346 C246,430 354,430 356,346z", RUST), pearls="".join(disc(x, y, 12, WHITE) for x, y in pearls)) | up(26, dict(
        horns=mirror(path("M238,170 C176,188 112,170 86,86 C82,64 88,52 96,46 C108,104 148,138 238,132z", CREAM)), tips=mirror(path("M86,86 C82,64 88,52 96,46 C100,66 106,82 114,94 L94,106z", INK)),
        earrings=mirror(f'<circle cx="152" cy="246" r="19" fill="none" stroke="{MUSTARD}" stroke-width="9"/>'), ears=mirror(path("M230,196 C190,172 146,184 124,216 C158,244 206,238 238,222z", BROWN)), ears_in=mirror(path("M214,204 C186,192 162,200 146,214 C170,226 196,226 220,216z", PINK_D)),
        head=path("M300,136 C362,136 382,184 372,240 C364,284 354,306 352,330 H248 C246,306 236,284 228,240 C218,184 238,136 300,136z", RUST), head_shade=path("M346,150 C382,180 378,216 372,240 C364,284 354,306 352,330 H318 C340,280 350,220 346,150z", BROWN),
        muzzle=path("M300,296 C346,296 364,316 360,340 C354,366 326,372 300,372 C274,372 246,366 240,340 C236,316 254,296 300,296z", PINK_D), nose=mirror(oval(272, 332, 13, 9, BROWN))) | eyes(262, 263, 19) | dict(
        fringe=path("M300,112 C352,112 376,142 372,178 C384,206 384,226 392,246 C366,240 352,226 344,204 C340,226 330,240 312,254 C300,240 292,226 290,206 C278,232 250,248 212,250 C226,226 226,202 230,176 C226,142 248,112 300,112z", MUSTARD), locks=line("M300,126 C296,150 292,176 290,200 M336,136 C344,160 346,180 344,198 M262,138 C250,164 250,190 244,214", OCHRE, 7))) | dict(
        paper=pages(RED, WINE), hands=down(hooves(INK, OCHRE)))


def giraffe():
    patch = lambda x, y, s=1, t=0: at(x, y, t, path("M-17,-10 L2,-18 L18,-6 L13,14 L-8,17z", BROWN), s)
    many = lambda *all_: "".join(patch(*a) for a in all_)
    return scene(JADE, (22, 226, 100, 116), hill(22, 226)) | dict(legs=legs(MUSTARD), legs_shade=legs_shade(OCHRE), hooves_low=both(lambda x: path(f"M{x - 32},728 H{x + 32} L{x + 38},768 H{x - 38}z", INK))) | clothes(PINK, PINK_D) | dict(
        neck=path("M252,338 C262,300 264,260 258,220 H342 C336,260 338,300 348,338 L300,462z", MUSTARD), neck_shade=path("M342,220 C336,260 338,300 348,338 L300,462 C322,380 322,290 312,220z", OCHRE),
        lapels=mirror(path("M252,338 L228,352 L218,408 L244,408 L244,428 L300,486 V452z", CREAM)),
        horns=mirror(line("M272,104 L264,58", OCHRE, 17)), tips=mirror(disc(263, 48, 15, BROWN)), ears=mirror(path("M250,142 C212,102 170,106 146,124 C162,164 208,174 252,168z", OCHRE)), ears_in=mirror(path("M236,142 C208,122 184,122 166,130 C182,152 210,158 238,156z", CREAM)),
        head=path("M300,80 C352,80 366,118 358,158 C352,194 342,208 344,234 C346,276 326,294 300,294 C274,294 254,276 256,234 C258,208 248,194 242,158 C234,118 248,80 300,80z", MUSTARD),
        head_shade=path("M336,90 C366,112 362,138 358,158 C352,194 342,208 344,234 C346,276 326,294 300,294 C334,264 316,220 328,176 C336,142 342,116 336,90z", OCHRE),
        muzzle=path("M300,226 C330,226 344,242 340,262 C334,284 318,292 300,292 C282,292 266,284 260,262 C256,242 270,226 300,226z", CREAM), nose=mirror(oval(281, 254, 8, 6, BROWN)),
        spots=many((300, 104, 1, 10), (284, 200, .7), (318, 200, .7, 50), (286, 312, .8), (320, 318, .8, 40), (200, 612, 1.1), (232, 648, .95, 40), (212, 692, .85, 10), (362, 614, 1.1, 30), (390, 654, .95), (372, 696, .85, 50)),
        scarf=path("M244,336 C280,354 320,354 356,336 L362,370 C322,392 278,392 238,370z", RED) + path("M312,372 L352,366 L372,430 L330,440z", RED), scarf_shade=line("M330,384 L346,424", WINE, 7), scarf_knot=oval(322, 372, 19, 16, WINE),
        glasses=mirror(path("M222,130 C246,122 284,128 298,140 C298,174 280,190 260,188 C238,186 224,166 222,130z", INK)) + line("M288,142 H312", INK, 9), glints=mirror(line("M242,144 L256,140", WHITE, 7)),
        paper=down(path("M154,440 H446 V566 H346 V706 L330,694 L314,708 L298,694 L282,708 L268,694 L254,706 V566 H154z", WHITE)), roll=down(band(146, 424, 308, 32, WHITE, 16) + line("M158,458 H442", SAND, 6) + oval(442, 440, 13, 16, SAND) + oval(442, 440, 5, 7, INK) + path("M322,566 H346 V706 L330,694 L322,701z", SAND)),
        hands=down(hooves(INK, OCHRE)))


def monkey():
    return scene(MUSTARD, (484, 300, 100, 116), hill(484, 300)) | dict(tail=line("M388,660 C430,748 556,752 556,694 C556,656 504,660 510,694", BROWN, 22), legs=legs(BROWN) + both(lambda x: oval(x, 746, 50, 24, BROWN)), legs_shade=legs_shade(INK).replace("738", "726"),
        toes=both(lambda x: "".join(oval(x + d, 750, 8, 12, PINK) for d in (-28, -9, 10, 29)))) | clothes(JADE, PINE) | dict(
        shirt=path("M252,338 H348 L300,470z", WHITE), tie=path("M282,350 H318 L312,376 L328,450 L300,480 L272,450 L288,376z", RED), knot=line("M288,376 H312", WINE, 6), lapels=mirror(path("M254,336 L226,356 L214,412 L240,410 L240,430 L300,492 L300,470z", PINE)),
        ears=mirror(disc(186, 218, 44, BROWN)), ears_in=mirror(disc(188, 220, 25, PINK_D)), head=path("M300,92 C372,92 410,146 408,214 C406,290 362,336 300,336 C238,336 194,290 192,214 C190,146 228,92 300,92z", BROWN), head_shade=path("M372,120 C400,146 409,180 408,214 C406,290 362,336 300,336 C372,310 398,220 372,120z", INK),
        face=mirror(disc(260, 204, 48, PINK)) + oval(300, 272, 78, 54, PINK) + band(262, 180, 76, 70, PINK), nose=mirror(oval(289, 252, 6, 5, INK)) + line("M272,290 H328", INK, 6)) | eyes(196, 258, 23) | dict(
        hat=path("M212,128 C208,54 246,24 300,24 C354,24 392,54 388,128z", INK) + oval(300, 128, 122, 16, INK), hat_band=path("M212,96 Q300,112 388,96 L388,118 Q300,134 212,118z", RED),
        paper=pages(CREAM, SAND), hands=mirror(oval(166, 534, 28, 24, BROWN)))


def fox():
    return scene(PINK, (478, 270, 100, 116), hill(478, 270)) | dict(tail=path("M370,700 C420,640 520,636 586,694 C560,764 450,784 370,744z", RUST), tail_tip=path("M516,655 C544,660 568,676 586,694 C572,730 536,752 498,762 L512,732 L494,712 L516,690z", WHITE),
        legs=legs(RUST), legs_shade=legs_shade(BROWN), socks=both(lambda x: path(f"M{x - 37},676 L{x - 18},690 L{x},676 L{x + 18},690 L{x + 37},676 L{x + 32},742 H{x - 32}z", INK) + oval(x, 746, 46, 22, INK))) | clothes(PINE, INK) | dict(
        shirt=path("M252,338 H348 L300,470z", WHITE), lapels=mirror(path("M254,336 L226,356 L214,412 L240,410 L240,430 L300,492 L300,470z", INK)),
        scarf=path("M250,336 C282,354 318,354 350,336 L354,372 C346,412 324,436 300,450 C276,436 254,412 246,372z", MUSTARD), scarf_shade=line("M272,370 Q280,400 296,418 M328,370 Q320,400 304,418", OCHRE, 7),
        ears=mirror(path("M186,196 C166,150 164,98 178,52 C216,66 250,88 276,118z", RUST)), ears_in=mirror(path("M196,160 C184,132 184,104 190,82 C212,92 230,104 244,120z", INK)),
        head=path("M300,104 C372,104 420,158 436,216 C404,254 352,302 300,344 C248,302 196,254 164,216 C180,158 228,104 300,104z", RUST), head_shade=path("M350,114 C398,134 426,180 436,216 C404,254 352,302 300,344 C350,280 376,190 350,114z", BROWN),
        cheeks=path("M164,216 C214,214 262,240 284,296 L300,344 C248,302 196,254 164,216z", WHITE), cheek_dark=path("M436,216 C386,214 338,240 316,296 L300,344 C352,302 404,254 436,216z", SAND), nose=path("M276,314 C288,304 312,304 324,314 C322,332 310,344 300,346 C290,344 278,332 276,314z", INK)) | eyes(196, 250, 22) | dict(
        monocle=f'<circle cx="350" cy="204" r="36" fill="none" stroke="{MUSTARD}" stroke-width="8"/>' + line("M382,222 C408,280 408,340 384,392", MUSTARD, 5),
        paper=pages(RED, WINE),
        hands=mirror(oval(164, 534, 28, 25, INK)))


def dalmatian():
    spots = lambda *all_: "".join(oval(x, y, rx, ry, INK, t) for x, y, rx, ry, t in all_)
    return scene(RUST, (484, 300, 100, 116), hill(484, 300)) | dict(legs=legs(WHITE) + both(lambda x: oval(x - 2, 746, 48, 24, WHITE)), legs_shade=legs_shade(SAND).replace("738", "728"),
        legs_spots=spots((202, 612, 13, 10, 20), (232, 640, 9, 12, 10), (206, 668, 10, 8, 0), (228, 704, 9, 7, 30), (362, 608, 10, 13, 0), (394, 632, 12, 9, 30), (368, 662, 9, 10, 0), (386, 700, 8, 10, 0)) + both(lambda x: line(f"M{x - 16},748 v14 M{x + 10},748 v14", INK, 5))) | clothes(JADE, PINE) | dict(
        stripe=line("M190,402 Q300,440 410,402", CREAM, 13),
        head=path("M300,104 C362,104 394,140 390,196 C386,240 364,256 358,292 C352,328 328,342 300,342 C272,342 248,328 242,292 C236,256 214,240 210,196 C206,140 238,104 300,104z", WHITE), head_shade=path("M350,116 C382,134 393,162 390,196 C386,240 364,256 358,292 C352,328 328,342 300,342 C338,316 322,270 342,230 C356,196 360,150 350,116z", SAND),
        ears=mirror(path("M242,116 C196,104 158,136 150,196 C146,240 160,274 184,278 C210,266 222,214 236,178z", INK)), spots=spots((284, 232, 9, 7, 20), (330, 250, 8, 10, 0), (262, 268, 7, 6, 0), (300, 172, 11, 8, 10), (346, 292, 6, 7, 0), (266, 306, 6, 5, 0)),
        nose=path("M272,270 C286,262 314,262 328,270 C326,288 312,298 300,300 C288,298 274,288 272,270z", INK) + line("M300,300 V316 M286,320 H314", INK, 6)) | eyes(206, 254, 22, INK) | dict(
        collar=band(238, 334, 124, 26, JADE, 13) + band(230, 354, 140, 32, JADE, 16), collar_shade=line("M250,358 H350", PINE, 6),
        strap=line("M216,130 H384", RED, 20), goggles=path("M238,92 H362 C378,92 384,106 380,124 C376,146 362,160 342,160 C322,160 316,146 300,146 C284,146 278,160 258,160 C238,160 224,146 220,124 C216,106 222,92 238,92z", MUSTARD),
        lens=path("M244,104 H356 C368,104 370,114 367,126 C363,140 354,147 342,147 C326,147 318,133 300,133 C282,133 274,147 258,147 C246,147 237,140 233,126 C230,114 232,104 244,104z", JADE), glint=line("M250,118 L270,114 M326,118 L336,116", WHITE, 7),
        paper=pages(CREAM, SAND),
        hands=mirror(oval(166, 534, 28, 24, WHITE)), fingers=mirror(line("M160,538 v12 M176,538 v12", INK, 5)))


def frog():
    foot = lambda x: path(f"M{x - 30},724 H{x + 30} L{x + 56},764 L{x + 28},756 L{x},772 L{x - 28},756 L{x - 56},764z", LEAF)
    return scene(PINK_D, (484, 300, 100, 116), hill(484, 300)) | dict(legs=legs(LEAF) + both(foot), legs_shade=legs_shade(JADE).replace("738", "724")) | clothes(RED, WINE) | dict(
        shirt=path("M252,338 H348 L300,470z", WHITE), lapels=mirror(path("M254,336 L226,356 L214,412 L240,410 L240,430 L300,492 L300,470z", WINE)),
        jabot=path("M262,346 H338 C352,372 340,384 330,386 C340,404 330,418 320,420 C324,440 312,452 300,454 C288,452 276,440 280,420 C270,418 260,404 270,386 C260,384 248,372 262,346z", WHITE), jabot_folds=line("M274,384 Q300,396 326,384 M283,418 Q300,428 317,418", SAND, 6),
        head=mirror(disc(228, 130, 46, LEAF)) + path("M300,138 C400,138 454,180 454,234 C454,302 380,336 300,336 C220,336 146,302 146,234 C146,180 200,138 300,138z", LEAF), head_shade=path("M388,152 C432,170 454,200 454,234 C454,302 380,336 300,336 C392,318 430,230 388,152z", JADE),
        jaw=path("M148,252 H452 C440,308 374,336 300,336 C226,336 160,308 148,252z", CREAM), mouth=line("M150,252 H450", PINE, 7) + mirror(oval(284, 208, 6, 5, PINE))) | eyes(122, 228, 29, PINE) | dict(
        crown=path("M268,152 L258,96 L282,118 L300,82 L318,118 L342,96 L332,152z", MUSTARD), jewels=line("M272,146 H328", OCHRE, 8) + disc(300, 124, 7, RED),
        brooch=disc(300, 352, 12, MUSTARD), paper=pages(JADE, PINE), hands=mirror(oval(164, 534, 28, 25, LEAF)))


PARTS = {"Le lion": lion(), "Le panda": panda(), "La vache": cow(), "La girafe": giraffe(), "Le singe": monkey(), "Le renard": fox(), "Le dalmatien": dalmatian(), "La grenouille": frog()}
SERIES = {name: "".join(parts.values()) for name, parts in PARTS.items()}

if __name__ == "__main__":
    page = HERE / "ensemble-petit-coin-chic.html"
    page.write_text((HERE / "ensemble-petit-coin.html").read_text(encoding="utf-8").split("<div class='g'>")[0].replace("1100px", "2160px").replace("repeat(2,", "repeat(4,") + "<div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="480">{d}</svg><b>{n}</b></div>' for n, d in SERIES.items()) + "</div>", encoding="utf-8")
    photograph(page, 2160, 1560)
