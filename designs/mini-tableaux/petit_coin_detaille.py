"""Série « Au petit coin » : un animal très digne, assis aux toilettes, dans une salle de bain richement décorée.
Écrit ensemble-petit-coin-detaille.png. Dessins originaux ; décors volontairement détaillés, trois ou quatre tons par matière."""
import math
import random

from commun import HERE, at, band, disc, line, mirror, oval, path, photograph

INK, IVORY, BONE, SHADE, DUSK = "#1F1B1A", "#FBF0DA", "#EAD6B4", "#CDB48C", "#A58A66"
WOOD, WOOD_D, WOOD_L, BRASS, BRASS_L = "#9A5A2B", "#6B3A1D", "#C68142", "#C08A35", "#EDC777"
LEAF, LEAF_D, LEAF_L, LEAF_XL = "#4B7038", "#27452B", "#7F9C46", "#B9C46C"
_ids = iter(range(10000))


def clip(shape: str, inside: str) -> str:
    """`inside`, visible seulement dans le tracé `shape`."""
    i = f"pc{next(_ids)}"
    return f'<clipPath id="{i}"><path d="{shape}"/></clipPath><g clip-path="url(#{i})">{inside}</g>'


def rect(x, y, w, h) -> str:
    return f"M{x},{y} h{w} v{h} h{-w}z"


def poly(points, fill) -> str:
    return path("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points) + "z", fill)


def blade(x, y, turn, length, width, fill) -> str:
    """Une feuille ou une mèche en fuseau, qui part de (x, y)."""
    a = math.radians(turn)
    ux, uy = math.cos(a), math.sin(a)
    mx, my, w = x + ux * length * .45, y + uy * length * .45, width
    return path(f"M{x:.1f},{y:.1f} Q{mx - uy * w:.1f},{my + ux * w:.1f} {x + ux * length:.1f},{y + uy * length:.1f} Q{mx + uy * w:.1f},{my - ux * w:.1f} {x:.1f},{y:.1f}z", fill)


# ---------------------------------------------------------------- plantes

def frond(x, y, x1, y1, bend, size, colours, n=15) -> str:
    """Une palme : tige courbe et folioles des deux côtés."""
    cx, cy = (x + x1) / 2 + bend, min(y, y1) - abs(bend) * .5
    out = line(f"M{x},{y} Q{cx},{cy} {x1},{y1}", colours[0], 4)
    for i in range(2, n + 1):
        t = i / n
        px, py = (1 - t) ** 2 * x + 2 * t * (1 - t) * cx + t * t * x1, (1 - t) ** 2 * y + 2 * t * (1 - t) * cy + t * t * y1
        a = math.degrees(math.atan2((1 - t) * (cy - y) + t * (y1 - cy), (1 - t) * (cx - x) + t * (x1 - cx)))
        s = size * (.55 + .8 * math.sin(math.pi * min(1, t * .85 + .1)))
        out += blade(px, py, a + 48, s, s * .13, colours[1 + i % 2]) + blade(px, py, a - 48, s, s * .13, colours[2 + i % 2])
    return out


def palm(x, y, scale=1, flip=1) -> str:
    c = (LEAF_D, LEAF_D, LEAF, LEAF_L)
    tips = [(-130, -150, -20), (120, -170, 20), (-70, -240, -14), (60, -260, 10), (-150, -50, -40), (140, -60, 40), (0, -290, 6)]
    return at(x, y, 0, "".join(frond(0, 0, a, b, k, 50, c if i % 3 else (LEAF, LEAF, LEAF_L, LEAF_XL)) for i, (a, b, k) in enumerate(tips)), scale * flip, scale)


def big_leaf(x, y, turn, size, dark=False) -> str:
    """Une feuille de bananier : deux moitiés, nervures et un éclat de lumière."""
    a, b, v = (LEAF_D, LEAF, LEAF_L) if dark else (LEAF, LEAF_L, LEAF_XL)
    ribs = "".join(line(f"M{x_},0 Q{x_ + 14},{-14 * s} {x_ + 24},{-34 * s}", v if s > 0 else a, 2) for x_ in range(30, 160, 18) for s in (1, -1))
    shape = "M0,0 C30,-62 130,-60 200,0 C130,60 30,62 0,0z"
    return at(x, y, turn, clip(shape, path(shape, b) + path("M0,0 C60,10 130,8 200,0 V80 H0z", a) + ribs + path("M60,-60 L92,-60 L80,0 L60,0z", v)) + line("M-6,0 H196", v, 4), size)


def banana(x, y, scale=1, flip=1) -> str:
    leaves = [(-14, -70, -118, 1.0, True), (10, -80, -62, 1.05, True), (0, -120, -96, 1.15, False), (-20, -40, -152, .85, False), (22, -40, -28, .8, False), (-4, -60, -80, .8, True)]
    return at(x, y, 0, "".join(line(f"M0,0 Q{a * .4},{b * .6} {a},{b}", LEAF_L, 7) + big_leaf(a, b, t, s, d) for a, b, t, s, d in leaves), scale * flip, scale)


def ivy(x, y, lengths, seed) -> str:
    """Une plante retombante."""
    r, out = random.Random(seed), ""
    for i, length in enumerate(lengths):
        px = x + i * 17
        out += line(f"M{x + len(lengths) * 8},{y} Q{px},{y} {px},{y + length}", LEAF_D, 3)
        for k in range(12, length, 13):
            for s in (-1, 1):
                out += blade(px, y + k, 90 - s * r.uniform(35, 80), r.uniform(15, 22), 8, r.choice((LEAF, LEAF_L, LEAF_XL, LEAF_D)))
    return out


def basket(x, y, w, h, c1=WOOD_L, c2=INK) -> str:
    """Un panier tressé à zigzags, posé en (x, y) au sol."""
    shape = f"M{x - w / 2},{y - h} H{x + w / 2} L{x + w * .4},{y - 6} Q{x},{y + 8} {x - w * .4},{y - 6}z"
    inside = path(shape, c1)
    for j in range(int(h // 9)):
        inside += "".join(line(f"M{x - w / 2 + i * 12 + (6 if j % 2 else 0)},{y - h + 8 + j * 9} h6", WOOD if j % 3 else BRASS_L, 3) for i in range(int(w // 12) + 1))
    for k, dy in enumerate((.42, .58, .74)):
        pts = " L".join(f"{x - w / 2 + i * 14},{y - h * (1 - dy) + (9 if i % 2 else -9)}" for i in range(int(w // 14) + 2))
        inside += line("M" + pts, c2 if k != 1 else IVORY, 7)
    inside += path(f"M{x + w * .22},{y - h} H{x + w / 2} V{y + 9} H{x + w * .1}z", "#3A1C1066")
    return oval(x, y, w * .55, 10, "#1F1B1A55") + clip(shape, inside) + oval(x, y - h, w / 2, 9, WOOD_D) + line(f"M{x - w / 2},{y - h} Q{x},{y - h + 18} {x + w / 2},{y - h}", BRASS_L, 6)


# ---------------------------------------------------------------- pièce

def checker(top, light, dark, light2, dark2) -> str:
    """Un carrelage en damier qui fuit vers le fond ; à gauche dans la lumière, à droite dans l'ombre."""
    rows, y, h, out = [top], top, 11, ""
    while y < 800:
        y += h
        h *= 1.32
        rows.append(y)
    vy = top - 190

    def x_at(k, y_):
        return 300 + (k - .0) * 78 * (y_ - vy) / (800 - vy)
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        for k in range(-9, 9):
            shaded = k > 1
            c = ((light2 if shaded else light) if (j + k) % 2 else (dark2 if shaded else dark))
            out += poly([(x_at(k, a), a), (x_at(k + 1, a), a), (x_at(k + 1, b), b), (x_at(k, b), b)], c)
    return out


def frame(x, y, w, h, inside, wood=(WOOD, WOOD_L, WOOD_D)) -> str:
    """Un cadre avec passe-partout ; `inside` est dessiné dans un repère de 100 x 130."""
    m, s = 9, 9 + w * .1
    iw, ih = w - 2 * s, h - 2 * s
    art = f'<g transform="translate({x + s},{y + s}) scale({iw / 100},{ih / 130})">{clip(rect(0, 0, 100, 130), inside)}</g>'
    return (path(rect(x + 9, y + 11, w, h), "#1F1B1A66") + path(rect(x, y, w, h), wood[0]) + poly([(x, y), (x + w, y), (x + w - m, y + m), (x + m, y + m), (x + m, y + h - m), (x, y + h)], wood[1])
            + path(rect(x + w - 3, y, 3, h), wood[2]) + path(rect(x + m, y + m, w - 2 * m, h - 2 * m), IVORY) + path(f"M{x + m},{y + m} h{w - 2 * m} l-5,5 h{-w + 2 * m + 10} v{h - 2 * m - 10} l-5,5z", SHADE) + art)


def lamp(x, y, w=130) -> str:
    """Une suspension en rotin et sa lumière."""
    h = w * .62
    shape = f"M{x - w * .2},{y} H{x + w * .2} C{x + w * .42},{y + h * .3} {x + w / 2},{y + h * .7} {x + w / 2},{y + h} H{x - w / 2} C{x - w / 2},{y + h * .7} {x - w * .42},{y + h * .3} {x - w * .2},{y}z"
    ribs = "".join(line(f"M{x + k * w * .05},{y} Q{x + k * w * .13},{y + h * .4} {x + k * w * .14},{y + h}", BRASS_L if k < 1 else WOOD, 3) for k in range(-4, 5))
    ribs += "".join(line(f"M{x - w / 2},{y + h * t} H{x + w / 2}", WOOD_D, 2) for t in (.2, .4, .6, .8))
    return line(f"M{x},-5 V{y}", INK, 4) + oval(x, y + h, w * .47, 11, "#FFF3C4") + oval(x, y + h + 4, 17, 12, "#FFFFFF") + clip(shape, path(shape, WOOD_L) + ribs + path(rect(x + w * .24, y, w, h), "#6B3A1D77")) + line(f"M{x - w / 2},{y + h} Q{x},{y + h + 12} {x + w / 2},{y + h}", WOOD_D, 5)


def light(colour, *shapes) -> str:
    return "".join(poly(s, colour) for s in shapes)


def paper_stand(x, y) -> str:
    """Le dérouleur en laiton."""
    return (oval(x + 8, y + 2, 30, 8, "#1F1B1A55") + oval(x, y, 26, 7, BRASS) + oval(x - 3, y - 3, 22, 5, BRASS_L) + line(f"M{x},{y - 4} V{y - 150} Q{x},{y - 166} {x - 14},{y - 166} H{x - 46}", BRASS, 7)
            + line(f"M{x - 2},{y - 6} V{y - 146}", BRASS_L, 2) + path(f"M{x - 58},{y - 186} h40 v42 h-40z", IVORY) + path(f"M{x - 58},{y - 146} h26 v46 l-7,-4 l-6,5 l-6,-5 l-7,4z", BONE) + oval(x - 18, y - 165, 9, 21, BONE) + oval(x - 18, y - 165, 4, 9, WOOD_D)
            + line(f"M{x - 58},{y - 146} h26", SHADE, 2))


def toilet(white=IVORY, mid=BONE, dark=SHADE) -> str:
    bowl = "M190,592 C192,640 226,656 240,676 C250,700 244,724 236,752 H364 C356,724 350,700 360,676 C374,656 408,640 410,592z"
    return (oval(308, 752, 96, 13, "#1F1B1A66") + band(182, 432, 236, 26, white, 8) + band(192, 456, 216, 130, mid, 6) + band(192, 456, 60, 130, white, 6) + path(rect(372, 458, 36, 126), dark) + line("M186,456 H414", dark, 4)
            + clip(bowl, path(bowl, mid) + path("M180,590 H270 C262,640 274,690 268,760 H180z", white) + path("M356,590 H420 V760 H322 C342,700 330,650 356,590z", dark) + path("M390,590 H420 V700 H352 C380,660 384,640 390,590z", DUSK))
            + oval(300, 590, 116, 26, mid) + line("M186,594 C200,622 400,622 414,594", dark, 5) + line("M187,588 C196,612 330,616 372,610", white, 5) + band(230, 746, 140, 12, mid, 5))


def rug(y, main, second, third) -> str:
    """Un tapis en perspective, avec frange et motifs."""
    shape = f"M116,{y} H484 L560,812 H40z"
    out = path(shape, main)
    for k, c in ((8, third), (16, second)):
        out += line(f"M{122 - k * .3},{y + k} H{478 + k * .3}", c, 4)
    out += "".join(poly([(x, y + 44), (x + 19, y + 32), (x + 38, y + 44), (x + 19, y + 58)], second if i % 2 else third) for i, x in enumerate(range(94, 480, 42)))
    out += line(f"M96,{y + 70} H508", second, 5) + "".join(line(f"M{x},{y + 22 + (x * 7) % 40} h9", third, 2) for x in range(100, 500, 17))
    return clip(shape, out) + "".join(line(f"M{x},{y} v-6", second, 3) for x in range(120, 486, 9))


def newspaper(y=408, tilt=0) -> str:
    """Un journal ouvert, tenu à deux mains."""
    def column(x, y_, w, n, seed):
        r = random.Random(seed)
        return "".join(line(f"M{x},{y_ + i * 7} h{w * r.uniform(.72, 1):.0f}", DUSK, 2.4) for i in range(n))
    left, right = "M150,0 L300,24 V176 L166,148z", "M450,0 L300,24 V176 L434,148z"
    a = path("M156,-6 L300,18 L444,-6 L434,148 L300,176 L166,148z", SHADE) + path(left, IVORY) + path(right, BONE) + path("M300,24 L322,20 V172 L300,176z", SHADE)
    a += f'<g transform="skewY(9) translate(0,-24)">{band(172, 12, 112, 13, INK, 1)}{column(172, 36, 50, 13, 1)}{path(rect(230, 34, 54, 40), DUSK)}{path("M230,74 L248,48 L260,62 L270,54 L284,74z", WOOD_D)}{disc(272, 44, 5, BRASS_L)}{column(230, 82, 54, 6, 2)}</g>'
    a += f'<g transform="skewY(-9) translate(0,71)">{band(330, 14, 98, 9, WOOD_D, 1)}{column(330, 34, 44, 7, 3)}{column(384, 34, 44, 13, 4)}{path(rect(330, 86, 44, 34), "#B8432F")}{path("M336,112 L352,92 L368,112z", BRASS_L)}</g>'
    return at(0, y, tilt, a)


def limb(points, colour, width) -> str:
    return line(points, colour, width)


# ---------------------------------------------------------------- le lion

def tufts(cx, cy, rx, ry, n, length, width, colours, seed, start=0, stop=360) -> str:
    r = random.Random(seed)
    out = ""
    for i in range(n):
        a = start + (stop - start) * i / n + r.uniform(-4, 4)
        t = math.radians(a)
        out += blade(cx + rx * math.cos(t), cy + ry * math.sin(t), a + r.uniform(-12, 12) + 14 * math.cos(t), length * r.uniform(.8, 1.15), width, r.choice(colours))
    return out


def lion() -> str:
    wall, wall_d, wall_l = "#1F5A5C", "#143D42", "#3B7C78"
    G, G_L, G_D, G_XD, M1, M2, M3 = "#D6943F", "#F0BE6C", "#AE6A28", "#83481C", "#5A2A16", "#8A4019", "#B9601F"
    savanna = (path(rect(0, 0, 100, 130), "#F2C178") + disc(66, 44, 20, "#E9693A") + path("M0,72 L22,58 L46,70 L70,54 L100,70 V130 H0z", "#A65A48") + path("M0,84 Q50,74 100,86 V130 H0z", "#D08A34") + path("M0,104 Q40,94 100,108 V130 H0z", "#7B4A22")
               + line("M28,98 C30,80 26,70 30,54", INK, 4) + line("M29,72 L14,54 M29,66 L44,50", INK, 2.5) + oval(28, 48, 27, 8, INK) + oval(16, 54, 14, 5, INK) + oval(44, 52, 13, 5, INK))
    crown = path(rect(0, 0, 100, 130), "#EBD3A3") + path("M18,88 L10,42 L34,64 L50,28 L66,64 L90,42 L82,88z", BRASS) + path("M50,28 L66,64 L90,42 L82,88 H50z", "#8F5F22") + path(rect(18, 92, 64, 10), WOOD_D) + "".join(disc(x, y, 5, "#B8432F") for x, y in ((10, 38), (50, 23), (90, 38)))
    room = path(rect(0, 0, 600, 660), wall) + light(wall_l, [(0, 60), (250, 250), (250, 330), (0, 140)], [(0, 180), (250, 370), (250, 400), (0, 210)]) + path(rect(470, 0, 130, 660), wall_d)
    room += path(rect(0, 452, 600, 200), wall_d) + "".join(path(rect(x, 474, 66, 150), wall) + line(f"M{x},624 V474 H{x + 66}", "#0E2C30", 4) + line(f"M{x},626 H{x + 66} V476", wall_l, 3) for x in range(6, 600, 88)) + band(-5, 444, 610, 14, wall_l) + band(-5, 456, 610, 5, "#0E2C30") + band(-5, 636, 610, 22, "#0E2C30")
    floor = checker(656, "#F4E3C0", "#2C4A4C", "#CBB48B", "#172F33")
    decor = frame(36, 74, 142, 180, savanna) + frame(424, 104, 126, 158, crown) + lamp(487, -14, 136)
    plants = basket(76, 716, 104, 100) + banana(76, 622, .92) + palm(536, 628, .84) + basket(536, 720, 104, 100)
    body = "M208,560 C196,470 200,380 246,344 H354 C400,380 404,470 392,560z"
    torso = clip(body, path(body, G) + path("M250,340 H350 C366,420 358,500 340,570 H260 C242,500 234,420 250,340z", G_L) + path("M350,340 H410 V570 H350 C372,480 368,410 350,340z", G_D) + tufts(300, 390, 60, 60, 26, 60, 9, (M2, M3), 3, 10, 170))
    legs = ""
    for s, c in ((1, G), (-1, G)):
        x = 300 - s * 78
        leg = path(f"M{x - 50},604 C{x - 54},552 {x + 34},536 {x + 48},590 C{x + 50},630 {x + 32},650 {x + 30},690 L{x + 32},742 H{x - 34} L{x - 34},690 C{x - 38},650 {x - 50},634 {x - 50},604z", c)
        leg += path(f"M{x - 50},604 C{x - 50},566 {x - 14},552 {x + 6},556 C{x - 26},580 {x - 24},640 {x - 14},690 L{x - 12},742 H{x - 34} V690 C{x - 38},650 {x - 50},634 {x - 50},604z", G_L if s > 0 else G)
        leg += path(f"M{x + 48},590 C{x + 50},630 {x + 32},650 {x + 30},690 L{x + 32},742 H{x + 12} C{x + 14},690 {x + 8},640 {x + 34},566z", G_D)
        leg += oval(x - 4, 748, 46, 21, G_L if s > 0 else G) + path(f"M{x - 4},769 C{x + 22},769 {x + 42},760 {x + 42},748 C{x + 42},740 {x + 34},734 {x + 26},731 C{x + 28},750 {x + 16},762 {x - 4},769z", G_D) + "".join(line(f"M{x - 4 + d},{752} v14", G_XD, 3) for d in (-16, 0, 16))
        legs += leg
    arms = limb("M222,396 C180,430 150,470 160,506", G, 52) + limb("M212,398 C176,430 146,464 148,500", G_L, 14) + limb("M378,396 C420,430 450,470 440,506", G_D, 52) + limb("M374,398 C408,430 432,470 424,506", G, 22)
    paws = "".join(oval(x, 512, 27, 23, c) + "".join(line(f"M{x + d},{516} v14", G_XD, 3) for d in (-9, 2, 13)) for x, c in ((172, G_L), (428, G)))
    mane = tufts(300, 236, 92, 96, 44, 78, 13, (M1, INK), 1) + tufts(300, 232, 76, 82, 40, 74, 12, (M1, M2), 2) + tufts(300, 226, 58, 66, 36, 66, 11, (M2, M3), 5) + tufts(300, 222, 46, 54, 26, 48, 9, (M3, G_D), 7)
    ears = mirror(disc(226, 142, 27, G_D) + disc(228, 146, 17, M1) + blade(222, 160, -74, 30, 6, G_L) + blade(232, 162, -98, 26, 5, G_L))
    face = path("M300,142 C344,142 368,172 366,212 C364,250 346,300 300,302 C254,300 236,250 234,212 C232,172 256,142 300,142z", G)
    face += path("M330,150 C366,170 372,220 354,262 C344,290 322,302 300,302 C330,276 344,226 330,150z", G_D) + path("M282,146 H318 C314,186 318,220 332,246 H268 C282,220 286,186 282,146z", G_L)
    face += path("M300,240 C334,238 348,260 342,282 C334,310 312,322 300,322 C288,322 266,310 258,282 C252,260 266,238 300,240z", IVORY) + path("M330,250 C350,264 344,290 330,306 C318,318 306,322 300,322 C322,300 334,280 330,250z", SHADE)
    face += path("M274,232 C286,226 314,226 326,232 C324,248 310,260 300,262 C290,260 276,248 274,232z", "#3A1C18") + line("M284,234 Q294,231 304,233", "#B07A66", 3) + line("M300,262 V276 M300,276 C294,288 278,288 270,280 M300,276 C306,288 322,288 330,280", "#3A1C18", 4)
    face += "".join(disc(x, y, 2, G_XD) for x, y in ((276, 270), (284, 264), (272, 262), (324, 270), (316, 264), (328, 262)))
    face += mirror(path("M244,206 C252,194 274,194 284,212 C272,222 254,220 244,206z", INK) + path("M250,206 C258,199 272,200 279,211 C270,217 258,216 250,206z", "#E9B740") + disc(266, 208, 6, INK) + disc(268, 205, 2, "#FFF") + path("M238,204 C250,184 278,188 288,212 C274,198 254,196 238,204z", G_D) + line("M246,178 Q262,170 278,182", G_L, 7) + blade(262, 226, 150, 24, 3, M2)) + "".join(line(f"M{300 - s * 34},{y} q{-s * 34},{d} {-s * 64},{d * .4}", IVORY, 1.6) for s in (1, -1) for y, d in ((270, -8), (278, 2), (286, 12)))
    bow = mirror(path("M300,356 C272,330 240,336 232,346 C230,362 232,378 238,388 C260,392 284,380 300,366z", "#B8432F") + path("M300,362 C278,362 254,370 238,388 C260,392 284,380 300,366z", "#7E2A20") + line("M250,352 Q268,350 284,358", "#DE7A56", 4)) + band(288, 348, 24, 26, "#7E2A20", 7)
    return room + decor + floor + rug(728, "#B4532F", "#F0C987", "#6E2A1C") + plants + paper_stand(492, 742) + toilet() + torso + legs + mane + ears + face + bow + arms + newspaper(414) + paws


# ---------------------------------------------------------------- le panda

def panda() -> str:
    wall, wall_d, wall_l = "#D98E78", "#B96A58", "#EDB39A"
    B, B_L, B_XL, P, P_D, P_DD = "#26242B", "#45424E", "#6A6675", "#FBF3E4", "#DCCBB4", "#B7A48E"
    bamboo_art = path(rect(0, 0, 100, 130), "#EFE2C2") + disc(64, 40, 24, "#C9462F") + "".join(line(f"M{x},135 V{t}", c, 9) + "".join(line(f"M{x - 6},{y} h12", IVORY, 2) for y in range(t + 14, 130, 24)) for x, t, c in ((22, 6, LEAF_D), (42, 30, LEAF))) + blade(42, 50, -20, 44, 8, LEAF_D) + blade(42, 74, 16, 46, 8, LEAF) + blade(22, 30, 10, 40, 7, LEAF_L)
    tiles = path(rect(0, 400, 600, 260), "#F3E2C4") + "".join(band(x + (25 if j % 2 else 0) + 2, y + 2, 46, 20, c, 3) for j, y in enumerate(range(404, 650, 24)) for x in range(-50, 600, 50) for c in [("#2F6F66", "#3F857A", "#255A55", "#4E978A")[(x // 50 * 3 + j * 5) % 4]])
    room = path(rect(0, 0, 600, 420), wall) + light(wall_l, [(600, 40), (330, 220), (330, 300), (600, 120)], [(600, 160), (330, 340), (330, 370), (600, 190)]) + path(rect(0, 0, 150, 400), wall_d) + tiles + path(rect(0, 404, 150, 250), "#17403D66") + band(-5, 392, 610, 14, WOOD_L) + band(-5, 404, 610, 5, WOOD_D)
    room += band(-5, 640, 610, 18, WOOD_D)
    floor = path(rect(0, 656, 600, 144), WOOD) + "".join(poly([(300 + (k - .5) * 60, 656), (300 + (k + .5) * 60, 656), (300 + (k + .5) * 108, 800), (300 + (k - .5) * 108, 800)], (WOOD, WOOD_L, "#B26E35")[k % 3]) + line(f"M{300 + (k - .5) * 60},656 L{300 + (k - .5) * 108},800", WOOD_D, 3) for k in range(-6, 7))
    floor += "".join(line(f"M{x},{y} q18,-4 40,0", WOOD_D, 1.6) for x, y in ((40, 690), (120, 760), (190, 682), (420, 690), (500, 770), (540, 700), (70, 730)))
    decor = (disc(118, 170, 84, "#1F1B1A55") + disc(108, 160, 84, WOOD_L) + disc(108, 160, 73, WOOD_D) + disc(108, 160, 70, "#CFE0D6") + clip("M38,160 a70,70 0 1,0 140,0 a70,70 0 1,0 -140,0z", poly([(40, 200), (150, 70), (184, 70), (60, 220)], "#F3F7EC") + poly([(80, 230), (190, 100), (196, 112), (94, 236)], "#F3F7EC"))
             + frame(420, 60, 130, 168, bamboo_art, (INK, B_XL, INK)))
    # étagère, serviettes et flacons
    shelf = band(16, 336, 170, 12, WOOD_L) + band(16, 346, 170, 6, WOOD_D) + "".join(band(28, y, 66, 17, c, 8) + line(f"M34,{y + 12} h52", d, 2) for y, c, d in ((319, "#EFE2C2", SHADE), (302, "#C9462F", "#8E2B20"), (285, "#EFE2C2", SHADE)))
    shelf += path("M112,336 V300 Q112,292 120,290 V278 H132 V290 Q140,292 140,300 V336z", "#7A431C") + path("M130,290 Q140,292 140,300 V336 H130z", "#4E2810") + band(114, 306, 24, 18, BONE) + line("M126,278 V270 H112", INK, 5) + band(152, 302, 24, 34, IVORY, 5) + path(rect(166, 304, 10, 30), SHADE)
    bamboo = basket(520, 722, 108, 96, WOOD_L, "#2F6F66")
    stems = ""
    for i, (x, t, c) in enumerate(((484, 236, LEAF_D), (508, 170, LEAF), (532, 206, LEAF_L), (556, 150, LEAF_D), (574, 250, LEAF))):
        stems += line(f"M{520 + (x - 520) * .7},640 L{x},{t}", c, 11) + "".join(line(f"M{x + (520 + (x - 520) * .7 - x) * (y - t) / (640 - t) - 6:.0f},{y} h12", LEAF_XL, 3) for y in range(t + 30, 630, 52))
        r = random.Random(i)
        for y in range(t, 560, 40):
            bx = x + (520 + (x - 520) * .7 - x) * (y - t) / (640 - t)
            for s in (0, 180):
                a = r.uniform(-34, 34)
                stems += blade(bx, y, s + a, r.uniform(44, 66), 9, r.choice((LEAF, LEAF_L, LEAF_D, LEAF_XL))) + blade(bx, y, s + a + 24, r.uniform(34, 50), 8, r.choice((LEAF, LEAF_D)))
    plants = stems + bamboo + banana(66, 646, .62) + basket(66, 720, 104, 80, WOOD_L, "#C9462F")
    body = "M192,570 C172,470 186,366 252,336 H348 C414,366 428,470 408,570z"
    torso = clip(body, path(body, P) + path("M360,330 H430 V580 H330 C366,500 376,410 360,330z", P_D) + path("M180,330 H420 V404 C370,436 230,436 180,404z", B) + path("M180,330 H240 V410 L180,404z", B_L))
    legs = ""
    for s in (1, -1):
        x = 300 - s * 84
        legs += path(f"M{x - 54},606 C{x - 58},548 {x + 40},536 {x + 50},592 C{x + 52},634 {x + 38},660 {x + 38},742 H{x - 42} C{x - 40},670 {x - 54},640 {x - 54},606z", B) + path(f"M{x - 50},606 C{x - 50},572 {x - 24},556 {x},554 C{x - 30},578 {x - 34},640 {x - 24},700 L{x - 26},736 H{x - 40} C{x - 38},670 {x - 50},640 {x - 50},606z", B_L if s > 0 else B)
        legs += oval(x - 3, 738, 50, 34, B_L) + oval(x, 740, 46, 31, B) + oval(x - 2, 746, 21, 15, B_XL) + "".join(disc(x - 2 + d, 724 - e, 6.5, B_XL) for d, e in ((-26, -6), (-10, 4), (8, 4), (24, -6)))
        legs += "".join(blade(x + dx, 560 + dy, 120 - dx, 24, 4, B_XL) for dx, dy in ((-30, 14), (-14, 6), (4, 4), (-36, 32)))
    arms = limb("M212,382 C170,420 148,460 166,500", B, 58) + limb("M198,384 C164,418 138,452 146,488", B_L, 12) + limb("M388,382 C430,420 452,460 434,500", B, 58) + limb("M378,392 C410,424 428,456 418,488", B_L, 10)
    book = path("M166,416 L300,438 L434,416 V548 L300,574 L166,548z", "#8E2B20") + path("M174,410 L300,432 V564 L174,540z", "#C9462F") + path("M426,410 L300,432 V564 L426,540z", "#A83826") + path("M292,430 H308 V568 H292z", "#6B1E17") + path("M174,410 L300,432 L426,410 L420,404 L300,424 L180,404z", IVORY)
    book += f'<g transform="skewY(10) translate(0,-40)">{band(190, 432, 96, 116, "#C9462F")}{line("M192,434 h92 v104 h-92z", BRASS_L, 3)}{line("M236,526 V452", BRASS_L, 5)}{blade(236, 486, -30, 38, 7, BRASS_L)}{blade(236, 476, 210, 38, 7, BRASS_L)}{blade(236, 508, -20, 34, 6, BRASS_L)}{blade(236, 504, 200, 34, 6, BRASS_L)}</g>'
    book += f'<g transform="skewY(-10) translate(0,66)">{line("M318,434 h92 v104 h-92z", BRASS, 3)}{"".join(line(f"M336,{y} h{w}", BRASS_L, 5) for y, w in ((458, 56), (474, 40)))}{disc(364, 508, 15, BRASS)}</g>'
    paws = "".join(oval(x, 506, 30, 25, B) + oval(x - 4, 498, 18, 9, B_L) + "".join(line(f"M{x + d},{514} v12", B_XL, 3) for d in (-10, 2, 14)) for x in (176, 424))
    head = mirror(disc(206, 138, 36, B) + disc(202, 134, 22, B_L) + tufts(206, 138, 24, 24, 14, 20, 4, (B,), 2))
    skull = "M300,122 C378,122 420,176 418,244 C416,318 362,356 300,356 C238,356 184,318 182,244 C180,176 222,122 300,122z"
    head += tufts(300, 244, 104, 98, 46, 26, 6, (P, P_D), 8, 20, 160) + clip(skull, path(skull, P) + path("M372,120 H430 V370 H270 C370,330 404,230 372,120z", P_D) + path("M404,170 H430 V370 H320 C386,330 412,250 404,170z", P_DD))
    head += "".join(blade(300 + d, 128, -90 + d * 1.4, 26, 5, P) for d in (-16, -6, 4, 14))
    head += mirror(path("M210,226 C216,196 250,190 268,212 C280,232 264,262 240,272 C214,280 202,254 210,226z", B) + path("M214,228 C220,206 240,202 252,206 C232,214 222,234 222,262 C210,254 210,240 214,228z", B_L) + disc(246, 232, 12, "#5B3420") + disc(246, 232, 8, INK) + disc(249, 228, 3.5, "#FFF") + path("M230,226 C236,214 258,214 264,228 L262,218 C254,208 238,208 230,218z", B_L))
    head += oval(300, 296, 50, 36, "#FFFBF2") + path("M336,272 C356,290 350,318 322,330 C310,334 300,332 300,332 C326,322 340,300 336,272z", P_D) + path("M278,270 C288,262 312,262 322,270 C322,284 308,294 300,296 C292,294 278,284 278,270z", INK) + line("M288,272 Q296,268 306,270", B_XL, 3) + line("M300,296 V308 M300,308 C292,318 280,316 274,310 M300,308 C308,318 320,316 326,310", INK, 4)
    glasses = mirror(f'<circle cx="244" cy="238" r="42" fill="#FFFFFF22" stroke="{BRASS}" stroke-width="6"/>' + line("M216,222 A34,34 0 0 1 232,206", "#FFF", 4) + line("M203,232 L182,222", BRASS, 5)) + line("M286,232 Q300,222 314,232", BRASS, 6)
    return room + decor + shelf + floor + rug(730, "#27496B", "#EFE2C2", "#C9462F") + plants + paper_stand(466, 744) + toilet() + torso + legs + head + glasses + arms + book + paws


# ---------------------------------------------------------------- la vache highland

def cow() -> str:
    wall, wall_l, wall_d = "#6B3E4C", "#8A5762", "#482833"
    C, C_L, C_XL, C_D, C_DD = "#B9602A", "#DB8B45", "#F1BC7C", "#87401C", "#582612"
    flowers = "".join(at(x, y, t, blade(0, 0, -110, 24, 8, LEAF) + blade(0, 0, -50, 22, 7, LEAF_L) + "".join(at(0, -4, a, oval(0, -10, 6, 9, c)) for a in range(0, 360, 72)) + disc(0, -4, 4, BRASS_L), s) for x, y, t, s, c in
                      [(x + (38 if j % 2 else 0), y, (x * 7 + y) % 60 - 30, 1, ("#E9A79B", "#D9705F", "#F2D7B8")[(x // 76 + j) % 3]) for j, y in enumerate(range(20, 440, 62)) for x in range(10, 620, 76)])
    room = path(rect(0, 0, 600, 440), wall) + light(wall_l, [(0, 30), (240, 200), (240, 290), (0, 120)], [(0, 160), (240, 330), (240, 360), (0, 190)]) + path(rect(480, 0, 120, 440), wall_d) + flowers
    room += path(rect(0, 432, 600, 226), "#C9C2A0") + "".join(path(rect(x, 446, 3, 200), "#9A9474") + path(rect(x + 3, 446, 5, 200), "#E6E0C2") for x in range(0, 600, 34)) + path(rect(480, 432, 120, 226), "#6F6A5066") + band(-5, 424, 610, 15, "#E6E0C2") + band(-5, 438, 610, 5, "#87815F") + band(-5, 632, 610, 26, "#E6E0C2") + band(-5, 652, 610, 6, "#87815F")
    floor = checker(656, "#F1E1C6", "#8C4B45", "#CDB899", "#5E2F31")
    loch = path(rect(0, 0, 100, 130), "#E8D5B5") + path("M0,62 L26,26 L48,56 L70,34 L100,64 V90 H0z", "#6E7F8C") + path("M26,26 L34,38 L26,44 L18,38z", IVORY) + path("M0,70 Q30,56 60,72 T100,68 V90 H0z", "#7C6B45") + path(rect(0, 84, 100, 24), "#9DB7BC") + line("M14,92 h30 M52,98 h34 M26,103 h20", IVORY, 2) + path("M0,106 Q50,98 100,110 V130 H0z", "#A2552D") + "".join(blade(x, 130, -90 + (x % 9 - 4) * 4, 22, 3, "#C97B9B") for x in range(4, 100, 9))
    # fenêtre et sa jardinière
    window = path(rect(436, 60, 140, 220), WOOD_D) + path(rect(430, 54, 140, 220), IVORY) + path(rect(442, 66, 116, 196), "#A9CBD0") + path("M442,200 Q480,168 520,192 T558,184 V262 H442z", LEAF_L) + path("M442,224 Q500,200 558,222 V262 H442z", LEAF) + oval(476, 104, 22, 9, IVORY) + oval(492, 98, 18, 9, IVORY) + band(495, 64, 10, 200, IVORY) + band(442, 156, 116, 10, IVORY) + line("M505,66 V262 M442,166 H558", SHADE, 2)
    window += path("M424,46 H474 C470,120 446,170 424,190z", "#D9705F") + line("M438,50 C438,110 432,150 428,176 M456,50 C454,100 444,140 436,164", "#9C3F3A", 4) + path("M582,46 H534 C538,120 560,170 582,190z", "#B3504A") + line("M568,50 C568,110 572,150 578,176 M550,50 C552,100 562,140 570,164", "#7B2F30", 4) + line("M412,46 H592", BRASS, 8) + disc(412, 46, 8, BRASS_L) + disc(592, 46, 8, BRASS_L) + band(422, 270, 158, 13, IVORY) + band(422, 281, 158, 5, SHADE)
    decor = frame(30, 62, 142, 184, loch) + window + band(452, 236, 100, 34, "#A2552D", 4) + band(446, 230, 112, 11, "#C9774A", 3) + "".join(blade(x, 232, -90 + (x - 500) * .9, 42, 7, (LEAF, LEAF_L, LEAF_D)[x % 3]) for x in range(458, 548, 8)) + "".join(disc(x, y, 7, c) + disc(x, y, 2.5, BRASS_L) for x, y, c in ((464, 200, "#E9A79B"), (484, 190, IVORY), (504, 196, "#E9A79B"), (524, 188, "#D9705F"), (540, 202, IVORY)))
    # le meuble-vasque à gauche
    sink = path("M-5,560 H120 V730 H-5z", WOOD) + path(rect(104, 560, 16, 170), WOOD_D) + line("M8,580 H96 V712 H8z", WOOD_D, 3) + line("M10,582 H94", WOOD_L, 3) + disc(86, 642, 5, BRASS_L) + band(-5, 546, 136, 17, "#5C5852") + line("M0,549 H126", "#A19B8E", 3) + path("M2,492 H116 C114,524 90,546 60,546 C28,546 4,524 2,492z", IVORY) + path("M84,492 H116 C114,524 90,546 60,546 C80,532 88,512 84,492z", SHADE) + oval(59, 492, 57, 9, BONE) + oval(59, 494, 48, 6, DUSK)
    sink += line("M14,490 V446 Q14,430 30,430 Q46,430 46,446 V456", BRASS, 9) + line("M12,488 V448", BRASS_L, 2) + path("M34,600 H78 V694 l-7,-5 l-7,5 l-8,-5 l-8,5 l-7,-5 l-7,5z", "#E9A79B") + path(rect(34, 626, 44, 8), "#D9705F") + path(rect(34, 642, 44, 4), IVORY) + path(rect(66, 600, 12, 88), "#B9786F")
    plants = palm(540, 632, .72) + basket(540, 722, 108, 98, WOOD_L, "#8C4B45")
    body = "M196,572 C170,470 186,376 250,344 H350 C414,376 430,470 404,572z"
    r = random.Random(4)

    def hair(x0, x1, y0, y1, n, length, colours, lean=0, width=6):
        rows = sorted((r.uniform(y0, y1), r.uniform(x0, x1)) for _ in range(n))
        return "".join(blade(x, y, 90 + lean + (300 - x) * .1 + r.uniform(-12, 12), length * r.uniform(.8, 1.2), width, r.choice(colours)) for y, x in rows)
    torso = path(body, C) + clip(body, path("M350,340 H430 V580 H340 C380,500 384,410 350,340z", C_D) + hair(190, 330, 340, 540, 70, 48, (C_L, C, C_D, C_XL)) + hair(320, 410, 340, 540, 46, 48, (C_D, C, C_DD)))
    legs = ""
    for s in (1, -1):
        x = 300 - s * 82
        shape = f"M{x - 50},606 C{x - 54},550 {x + 38},538 {x + 48},592 C{x + 50},632 {x + 34},660 {x + 32},728 H{x - 34} C{x - 34},670 {x - 50},640 {x - 50},606z"
        legs += path(f"M{x - 30},716 H{x + 30} L{x + 38},764 H{x - 38}z", INK) + path(f"M{x - 26},720 H{x - 6} L{x - 8},760 H{x - 34}z", "#54494A") + line(f"M{x},724 V764", "#0E0B0B", 4) + path(shape, C if s > 0 else C_D)
        legs += hair(x - 40, x + 38, 562, 690, 46, 40, (C_L, C, C_XL, C_D) if s > 0 else (C, C_D, C_L, C_DD)) + hair(x - 34, x + 34, 690, 712, 16, 40, (C_L, C_XL, C) if s > 0 else (C, C_L, C_D))
    arms = limb("M214,392 C172,426 146,466 164,506", C, 52) + hair(150, 214, 396, 476, 26, 40, (C_L, C, C_XL), 14) + limb("M386,392 C428,426 454,466 436,506", C_D, 52) + hair(388, 452, 396, 476, 26, 40, (C_D, C, C_DD), -14)
    hooves = "".join(path(f"M{x - 24},498 C{x - 22},480 {x + 22},480 {x + 24},498 L{x + 20},530 H{x - 20}z", INK) + path(f"M{x - 20},498 C{x - 18},488 {x - 6},486 {x - 4},488 L{x - 6},526 H{x - 16}z", "#54494A") + line(f"M{x},488 V530", "#0E0B0B", 3) for x in (174, 426))
    # un magazine de mode
    mag = path("M176,414 L300,434 L424,414 V552 L300,574 L176,552z", SHADE) + path("M172,408 L300,430 V566 L172,544z", "#E9A79B") + path("M428,408 L300,430 V566 L428,544z", "#F4E3C0") + path("M300,430 L316,427 V563 L300,566z", SHADE)
    mag += f'<g transform="skewY(9.7) translate(0,-44)">{band(186, 436, 100, 16, "#8C2F3A", 2)}{oval(236, 508, 27, 33, IVORY)}{path("M210,488 C214,458 258,458 262,488 C250,478 222,478 210,488z", "#8C2F3A")}{path("M194,486 Q236,466 278,486 Q236,480 194,486z", "#8C2F3A")}{oval(226, 502, 9, 6, INK)}{oval(248, 502, 9, 6, INK)}{line("M234,501 h6", INK, 3)}{line("M230,524 Q238,530 246,523", "#C9462F", 5)}</g>'
    mag += f'<g transform="skewY(-9.7) translate(0,59)">{"".join(line(f"M330,{y} h{w}", DUSK, 2.6) for y, w in ((444, 80), (452, 74), (460, 80), (468, 60)))}{band(328, 480, 40, 54, "#8C4B45")}{"".join(at(348, 506, a, oval(0, -10, 6, 10, "#E9A79B")) for a in range(0, 360, 60))}{disc(348, 506, 5, BRASS_L)}{"".join(line(f"M378,{y} h{w}", DUSK, 2.6) for y, w in ((484, 34), (492, 30), (500, 34), (508, 26), (516, 34), (524, 22)))}</g>'
    horns = mirror(path("M236,168 C180,186 116,172 88,92 C78,62 84,48 92,40 C100,100 140,140 226,136z", BONE) + path("M236,168 C180,186 116,172 88,92 C124,150 176,160 232,154z", DUSK) + path("M88,92 C78,62 84,48 92,40 C94,62 100,80 108,94z", "#4A3A34") + line("M112,92 C132,124 172,138 214,140", IVORY, 5))
    ears = mirror(path("M224,196 C186,176 148,186 130,214 C158,240 200,238 232,222z", C_D) + path("M214,204 C188,194 164,198 148,212 C170,226 200,226 222,216z", "#E0A08C") + hair(136, 210, 206, 226, 13, 40, (C, C_L, C_D), 8, 5))
    face = path("M300,140 C356,140 378,184 370,236 C364,276 352,306 350,328 C344,362 256,362 250,328 C248,306 236,276 230,236 C222,184 244,140 300,140z", C) + path("M346,154 C382,186 372,240 362,276 C356,300 352,316 350,328 L322,330 C344,270 352,214 346,154z", C_D) + path("M262,200 C258,250 270,290 274,316 H300 V200z", C_L)
    face += mirror(oval(256, 252, 14, 11, INK) + disc(259, 248, 4, "#FFF") + line("M240,244 Q256,234 272,246", C_DD, 4))
    face += path("M300,300 C342,298 362,318 358,344 C352,372 324,380 300,380 C276,380 248,372 242,344 C238,318 258,298 300,300z", "#DD9C8A") + path("M346,310 C364,328 358,356 338,370 C326,378 310,380 300,380 C332,366 350,344 346,310z", "#B06B61") + mirror(path("M256,336 C260,322 280,322 284,336 C278,348 262,348 256,336z", "#4A2422")) + line("M274,316 Q300,308 322,314", "#F5C7B5", 5) + line("M270,362 Q300,372 330,362", "#7A3C38", 4)
    fringe = tufts(300, 150, 30, 14, 16, 36, 8, (C_L, C, C_XL), 5, 180, 360)
    for i in range(46):
        x = 236 + (i * 37) % 128
        t = abs(x - 300) / 64
        fringe += blade(300 + (x - 300) * .55, 138 + 8 * t, 90 - (x - 300) * .52, r.uniform(84, 116) - 10 * t, 9, r.choice((C_L, C, C_XL, C_D) if x < 330 else (C, C_D, C_L)))
    return room + decor + floor + rug(730, "#D8B074", "#6B3E4C", "#F4E3C0") + sink + plants + paper_stand(482, 744) + toilet() + torso + legs + horns + ears + face + fringe + arms + mag + hooves


# ---------------------------------------------------------------- la girafe

def giraffe() -> str:
    wall, wall_l, wall_d = "#4E6440", "#71854F", "#32462F"
    F, F_L, F_D, S, S_D = "#F0CE92", "#FBE6BD", "#CFA264", "#A4582A", "#6E3518"
    r = random.Random(11)

    def spots(x0, y0, x1, y1, step, dark_from=1e9):
        out = ""
        for j, y in enumerate(range(int(y0), int(y1) + step, step)):
            for x in range(int(x0) - step, int(x1) + step, step):
                cx, cy = x + (step / 2 if j % 2 else 0) + r.uniform(-3, 3), y + r.uniform(-3, 3)
                n = r.choice((5, 6))
                a0 = r.uniform(0, 60)
                pts = [(cx + step * .47 * r.uniform(.8, 1.08) * math.cos(math.radians(a0 + k * 360 / n)), cy + step * .47 * r.uniform(.8, 1.08) * math.sin(math.radians(a0 + k * 360 / n))) for k in range(n)]
                out += poly(pts, S_D if cx > dark_from else S)
        return out
    leaves = path(rect(0, 0, 100, 130), "#E9D6AE") + line("M50,130 C48,90 54,50 50,14", LEAF_D, 3) + "".join(blade(50, y, a, 44, 9, c) for y, a, c in ((110, -30, LEAF), (104, 210, LEAF_D), (84, -34, LEAF_D), (78, 214, LEAF_L), (58, -40, LEAF_L), (52, 220, LEAF), (32, -56, LEAF), (28, 236, LEAF_D), (18, -88, LEAF_L)))
    abstract = path(rect(0, 0, 100, 130), "#D98E4A") + disc(34, 44, 26, "#F4E3C0") + path("M0,90 C30,60 60,110 100,74 V130 H0z", "#8A3F24") + path("M0,108 C40,90 60,124 100,102 V130 H0z", INK) + line("M58,20 C78,30 84,54 70,70", INK, 4)
    room = path(rect(0, 0, 600, 660), wall) + light(wall_l, [(600, 90), (350, 270), (350, 350), (600, 170)], [(600, 210), (350, 390), (350, 420), (600, 240)]) + path(rect(0, 0, 120, 660), wall_d)
    room += "".join(line(f"M{x},0 V460", wall_d, 2) for x in range(0, 600, 24)) + path(rect(0, 460, 600, 200), "#EFE0BE") + "".join(band(x + 2, y + 2, 36, 36, ("#F7ECD0", "#E4D0A6", "#EFE0BE")[(x // 40 + y // 40 * 2) % 3], 2) for y in range(462, 640, 40) for x in range(0, 600, 40)) + "".join(line(f"M{x},{y} h40 M{x},{y} v40", SHADE, 2) for y in range(462, 640, 40) for x in range(0, 600, 40)) + path(rect(0, 460, 120, 200), "#6E573466") + band(-5, 450, 610, 14, "#2C3B2A") + band(-5, 640, 610, 18, "#2C3B2A")
    floor = checker(656, "#F4E3C0", INK, "#CBB48B", "#0E0C0C")
    decor = frame(28, 92, 134, 172, leaves, (BRASS, BRASS_L, WOOD_D)) + frame(440, 70, 128, 160, abstract, (BRASS, BRASS_L, WOOD_D)) + frame(466, 254, 90, 106, savanna_small(), (INK, "#54494A", INK))
    shelf = band(14, 340, 150, 12, WOOD_L) + band(14, 351, 150, 6, WOOD_D) + band(38, 306, 46, 34, "#C9774A", 5) + path(rect(66, 308, 18, 32), "#8A3F24") + band(104, 290, 16, 50, "#8C2F3A") + band(120, 298, 13, 42, "#E4D0A6") + band(133, 286, 17, 54, "#27496B") + line("M106,300 h12 M135,298 h13", BRASS_L, 3) + ivy(28, 308, [110, 138, 86, 120, 74], 9)
    plants = banana(74, 640, .74) + basket(74, 722, 108, 90) + palm(538, 628, .8, -1) + basket(538, 722, 106, 100, WOOD_L, "#32462F")
    body = "M212,572 C192,480 206,404 262,376 H338 C394,404 408,480 388,572z"
    torso = clip(body, path(body, F) + spots(190, 380, 410, 570, 40, 340) + path("M356,370 H420 V580 H346 C376,500 376,430 356,370z", "#6E351833"))
    neck = "M258,410 C268,340 268,290 262,226 H338 C332,290 332,340 342,410 C330,430 270,430 258,410z"
    necks = "".join(blade(300 + s * 36, y, -90 + s * 62, 18, 6, c) for y in range(236, 392, 9) for s, c in ((1, S_D), (-1, S))) + clip(neck, path(neck, F) + spots(250, 226, 350, 420, 31, 318) + path("M326,220 H350 V430 H324 C336,350 318,290 326,220z", "#6E351844") + path("M258,226 H342 V250 C320,266 280,266 258,250z", "#6E351855"))
    legs = ""
    for s in (1, -1):
        x = 300 - s * 80
        shape = f"M{x - 42},606 C{x - 48},552 {x + 32},540 {x + 42},590 C{x + 44},626 {x + 26},650 {x + 22},690 L{x + 24},730 H{x - 24} L{x - 24},690 C{x - 28},650 {x - 42},634 {x - 42},606z"
        legs += path(f"M{x - 24},726 H{x + 24} L{x + 33},764 H{x - 33}z", S_D) + path(f"M{x - 20},728 H{x - 4} L{x - 6},760 H{x - 28}z", S) + line(f"M{x},730 V764", INK, 4) + clip(shape, path(shape, F) + spots(x - 46, 560, x + 46, 680, 31, x + 14) + path(f"M{x + 20},540 H{x + 50} V740 H{x + 6} C{x + 8},680 {x + 30},620 {x + 20},540z", "#6E351844"))
    arm_l, arm_r = "M206,428 C168,450 140,480 150,524 L190,534 C190,500 206,484 240,470z", "M394,428 C432,450 460,480 450,524 L410,534 C410,500 394,484 360,470z"
    arms = clip(arm_l, path(arm_l, F) + spots(140, 430, 240, 530, 29)) + clip(arm_r, path(arm_r, F) + spots(360, 430, 460, 530, 29, 0) + path(arm_r, "#6E351833"))
    hooves = "".join(path(f"M{x - 24},506 H{x + 24} L{x + 20},540 H{x - 20}z", S_D) + path(f"M{x - 20},508 H{x - 5} L{x - 6},536 H{x - 16}z", S) + line(f"M{x},508 V540", INK, 3) for x in (176, 424))
    head = mirror(path("M252,140 C214,108 176,110 152,126 C166,160 210,172 254,166z", F_D) + path("M240,142 C212,124 188,122 170,130 C184,150 214,158 242,156z", "#C9806A") + blade(236, 148, 200, 44, 5, F_L) + line("M274,98 L266,52", F_D, 15) + line("M270,96 L262,54", F_L, 5) + disc(265, 46, 13, S_D) + disc(261, 42, 5, S))
    face = path("M300,82 C346,82 362,116 356,154 C350,190 338,206 340,232 C344,272 324,290 300,290 C276,290 256,272 260,232 C262,206 250,190 244,154 C238,116 254,82 300,82z", F)
    face += path("M330,88 C362,108 362,146 352,170 C342,196 338,210 340,232 C344,272 324,290 300,290 C330,262 316,220 326,180 C334,146 338,116 330,88z", F_D) + "".join(poly(p, c) for p, c in (([(286, 90), (314, 90), (320, 108), (300, 118), (282, 108)], S), ([(268, 118), (282, 124), (278, 140), (264, 134)], S), ([(322, 120), (336, 116), (338, 134), (324, 140)], S_D), ([(292, 128), (308, 128), (310, 148), (300, 156), (290, 148)], S), ([(280, 172), (292, 166), (294, 186), (282, 190)], S), ([(306, 168), (320, 172), (316, 192), (306, 188)], S_D)))
    face += path("M300,222 C326,220 342,234 340,254 C336,280 318,290 300,290 C282,290 264,280 260,254 C258,234 274,220 300,222z", F_L) + path("M332,230 C346,250 334,282 300,290 C320,274 330,254 332,230z", F_D) + mirror(oval(282, 244, 6, 4, S_D, -20)) + line("M276,268 Q302,280 326,266", S_D, 4) + "".join(blade(300 + d, 88, -90 + d, 22, 5, S) for d in (-10, -3, 4, 11))
    glasses = mirror(path("M236,140 C250,130 280,132 294,142 C294,172 278,184 262,182 C246,180 236,164 236,140z", INK) + path("M243,144 C254,137 276,138 287,146 C286,166 275,176 263,175 C251,173 243,162 243,144z", "#3C5F6B") + path("M248,146 L264,142 L252,162z", "#9CC4C4")) + line("M292,146 Q300,140 308,146", INK, 6)
    scarf = path("M252,362 C282,382 318,382 348,362 L352,394 C320,414 280,414 248,394z", "#C9462F") + path("M326,372 L348,362 L352,394 C340,402 328,406 318,408z", "#8E2B20") + "".join(disc(x, y, 5, F_L) for x, y in ((264, 384), (284, 392), (304, 394), (324, 388), (342, 380)))
    return room + decor + shelf + floor + rug(730, "#C08A45", "#2C3B2A", "#F4E3C0") + plants + paper_stand(484, 744) + toilet() + torso + necks + legs + head + face + glasses + scarf + arms + phone_roll() + hooves


def savanna_small() -> str:
    return path(rect(0, 0, 100, 130), "#EFC27C") + disc(50, 52, 24, "#D9572F") + path("M0,84 Q50,70 100,86 V130 H0z", "#6E3518") + path("M0,104 Q50,96 100,108 V130 H0z", INK)


def phone_roll() -> str:
    """Un long rouleau de papier qu'elle lit comme un parchemin."""
    sheet_ = path("M176,452 C220,444 380,444 424,452 V560 C400,576 372,556 340,568 V716 C330,726 318,710 304,718 C290,726 276,712 260,720 V568 C230,556 204,576 176,560z", IVORY)
    sheet_ += path("M372,447 C396,448 412,450 424,452 V560 C408,570 392,566 372,564z", SHADE) + path("M314,566 L340,568 V716 C332,724 324,716 314,714z", SHADE) + path("M260,568 H340 V580 H260z", BONE)
    text = "".join(line(f"M{x},{y} h{w}", DUSK, 2.8) for x, y, w in ((206, 474, 150), (206, 486, 134), (206, 498, 146), (206, 510, 90), (206, 530, 142), (206, 542, 118), (272, 596, 52), (272, 608, 40), (272, 620, 48), (272, 632, 30), (272, 652, 50), (272, 664, 42), (272, 676, 48)))
    return sheet_ + text + oval(300, 448, 126, 15, BONE) + oval(300, 445, 122, 12, IVORY) + line("M190,452 C240,464 360,464 410,452", SHADE, 4) + oval(424, 446, 8, 14, SHADE) + oval(424, 446, 4, 7, WOOD_D)


SERIES = {"Le lion": lion, "Le panda": panda, "La vache": cow, "La girafe": giraffe}

if __name__ == "__main__":
    page = HERE / "ensemble-petit-coin-detaille.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Au petit coin</title><style>body{margin:0;width:1100px;background:#E6E3DE;font-family:Didot,Georgia,serif;color:#2A2A35;text-align:center}svg{display:block;border-radius:2px;box-shadow:2px 3px 4px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0 0 30px;padding-top:30px}.g{display:grid;grid-template-columns:repeat(2,480px);gap:34px 44px;justify-content:center}b{display:block;font-weight:400;font-size:24px;margin-top:16px}</style>"
                    "<h1>Au petit coin</h1><div class='g'>" + "".join(f'<div><svg viewBox="0 0 600 800" width="480">{d()}</svg><b>{n}</b></div>' for n, d in SERIES.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1560)
