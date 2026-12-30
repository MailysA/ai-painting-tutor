"""Série « Dolce vita » : six tableaux italiens indépendants, avec leurs étapes. Reprend les dessins de grande_tablee.py."""
import math
import re

import grande_tablee as g
from commun import HERE, at, band, disc, line, outline, oval, path, photograph, sheet
from grande_tablee import BLUSH, BUTTER, COBALT, COFFEE, CREAM, FOREST, GOLD, OLIVE, SILVER, STRIPE, TOMATO, WINE, blade, lemon, shade

DARK_TOMATO = "#C63A25"
TABLEAUX: dict[str, tuple] = {}  # cadrage et modèle à décalquer, repris par dolce_vita_tutoriels.py


def parts(drawing: str) -> list[str]:
    return re.findall(r"<g.*?</g>|<(?:path|circle|ellipse|rect)[^>]*/>", drawing)


def tableau(name, title, x, y, zoom, steps, model):
    """Cadre la toile sur (x, y) et écrit sa planche."""
    place = lambda drawing: f'<g transform="scale({zoom}) translate({-x},{-y})">{drawing}</g>'
    model = re.sub(r'<g opacity=".3">.*?</g>', "", model)
    TABLEAUX[name] = (x, y, zoom, model)
    if __name__ == "__main__":
        sheet(name, title, outline(place(model)), [(head, text, place(added)) for head, text, added in steps])


def wall(x, y, w, h, stripe=50.0):
    return band(x, y, w, h, WINE) + "".join(band(round(x + 2 * i * stripe, 1), y, stripe, h, STRIPE) for i in range(int(w / stripe / 2) + 1))


# 1. La femme au chapeau
w = parts(g.woman)
face, dress = w[4:8], w[8]
jewels = [disc(x, y, 12, CREAM) for x, y in ((176, 786), (214, 762), (252, 788), (374, 788), (412, 762), (450, 786))] + w[18:]
tableau("femme-au-chapeau", "La femme au chapeau", 0, 0, 1, [
    ("Le mur", "Couvrez de bordeaux. Une fois sec, des rayures à peine plus claires, au scotch de masquage.", wall(0, 0, 600, 800)),
    ("Cheveux et peau", "Les cheveux en brun très foncé, puis le visage et les épaules. L’ombre du cou est plus foncée.", "".join(w[:4])),
    ("La robe", "Une seule forme bleu cobalt, en deux couches.", dress),
    ("Le visage", "L’ombre du chapeau, le nez d’un seul trait, puis la bouche rouge.", "".join(face)),
    ("Le chapeau", "Tout en jaune, puis l’ombre ocre dessous et à droite. Le ruban rouge en dernier.", g.hat),
    ("Bijoux et pois", "Perles, boucles d’oreilles et pois de la robe, avec le bout du manche.", "".join(jewels)),
], "".join(w[:4]) + dress + w[4] + w[5] + w[6] + g.hat + "".join(jewels))

# 2. La fenêtre sur la mer : un mur uni, une arche, un grand soleil, un bateau
frame, opening = parts(g.window)[:2]
clip = g.window[g.window.index("<clipPath"):g.window.index("</clipPath>") + 11]
seen = lambda drawing: clip + f'<g clip-path="url(#w)">{drawing}</g>'
plain_wall = band(600, 0, 600, 860, WINE)
sill = band(600, 800, 600, 60, WINE) + band(616, 762, 568, 42, CREAM)
sun, sea, shallow = disc(900, 500, 140, TOMATO), band(660, 590, 480, 180, COBALT), path("M660,704 C780,676 900,724 1140,690 V770 H660z", "#7F9AD0")
hill_left, hill_right = path("M660,590 V500 C730,470 790,530 850,590z", FOREST), path("M1140,590 V520 C1080,510 1040,550 990,590z", OLIVE)
sails, hull = path("M954,480 C946,560 918,610 884,640 H954z", CREAM) + path("M968,500 C1000,550 1020,600 1026,640 H968z", BUTTER), path("M868,654 H1044 C1036,686 1016,700 992,700 H920 C894,700 876,686 868,654z", COFFEE)
sail_shade, reveal, sill_shade = path("M968,500 C1000,550 1020,600 1026,640 H1002 C1000,590 990,545 968,500z", GOLD), path("M680,762 V340 A220,220 0 0 1 900,120 H922 A220,220 0 0 0 702,340 V762z", "#E8CFAE"), band(640, 804, 520, 14, GOLD)
tableau("fenetre-sur-la-mer", "La fenêtre sur la mer", 600, 40, 1, [
    ("Le mur", "Couvrez toute la toile de bordeaux, en deux couches.", plain_wall),
    ("La fenêtre", "L’arche crème et son rebord, puis le ciel rose. L’arrondi intérieur se trace avec un bol de 11 cm.", frame + opening + sill),
    ("Soleil et mer", "Un rond rouge de 7 cm, puis la mer bleue. Posez du scotch pour un horizon bien droit.", seen(sun + sea) + sill),
    ("Le paysage", "Une colline de chaque côté, puis l’eau plus claire devant.", seen(hill_left + hill_right + shallow) + sill),
    ("Le bateau", "Deux voiles, une crème et une jaune, puis la coque brune.", sails + hull),
    ("Les ombres", "Une bande sable à gauche dans l’arche, une ocre sur la voile et une sous le rebord.", sail_shade + seen(reveal) + sill_shade),
], frame + opening + seen(sun + sea + hill_left + hill_right + shallow) + sails + hull + sill + sill_shade)

# 3. Les coquelicots
FLOWERS = [(1364, 270, 1.05, TOMATO, "#B52F20"), (1542, 170, .95, BLUSH, "#DE8F87"), (1676, 350, 1.05, TOMATO, "#B52F20"), (1322, 506, .72, BUTTER, GOLD), (1520, 390, .9, CREAM, "#E8CFAE"), (1700, 586, .7, BLUSH, "#DE8F87")]
petals = "".join("".join(at(x, y, 0, at(0, 0, a, path("M0,0 C-70,-30 -74,-108 -20,-116 C0,-104 14,-112 34,-112 C78,-96 60,-26 0,0z", c if i % 2 else d)), s) for i, a in enumerate(range(0, 360, 60))) for x, y, s, c, d in FLOWERS)
hearts = "".join(at(x, y, 0, disc(0, 0, 30, COFFEE) + "".join(disc(round(44 * math.cos(a / 5 * math.pi)), round(44 * math.sin(a / 5 * math.pi)), 5, COFFEE) for a in range(10)) + disc(0, 0, 11, OLIVE), s) for x, y, s, _, _ in FLOWERS)
leaves = g.flowers[:g.flowers.index('<g transform="translate(1364,270)')]
vase_shadow, stripes_ = g.vase[:g.vase.index("</g>") + 4], g.vase[g.vase.index("<clipPath"):]
tableau("coquelicots", "Les coquelicots", 1158, 38, 600 / 760, [
    ("Mur et table", "Le mur bordeaux et ses rayures, puis la table rose, séparés au scotch de masquage.", wall(1158, 0, 900, 1040, 63.3) + band(1100, 900, 900, 200, BLUSH)),
    ("Tiges et feuilles", "Les tiges olive au pinceau rond, puis les feuilles en deux verts.", leaves),
    ("Le vase", "Le vase en crème, en deux couches, et son ombre sur la table.", vase_shadow + path(g.VASE, CREAM)),
    ("Les rayures", "Quatre lignes bleues qui suivent la forme du vase. Assombrissez le côté droit.", stripes_),
    ("Les fleurs", "Six pétales par fleur : trois clairs, trois plus foncés.", petals),
    ("Les cœurs", "Un rond brun, puis des points tout autour avec le bout du manche.", hearts),
], leaves + path(g.VASE, CREAM) + stripes_ + petals + hearts)

# 4. La cafetière : un seul objet, trois gris pour le volume
STEEL_LIGHT, STEEL, STEEL_DARK = "#DCE5EA", "#A3B7BE", "#667C88"
red_wall = band(0, 0, 600, 800, TOMATO) + "".join(band(x, 0, 100, 800, DARK_TOMATO) for x in (0, 200, 400))
cream_table, pot_shadow = band(0, 620, 600, 180, CREAM), oval(392, 690, 176, 26, "#E8CFAE")


def facets(top, bottom):
    """Trois faces : claire à gauche, moyenne au milieu, foncée à droite."""
    return [path("M{},{} L{},{} L{},{} L{},{}z".format(*top[k], *top[k + 1], *bottom[k + 1], *bottom[k]), c) for k, c in enumerate((STEEL_LIGHT, STEEL, STEEL_DARK))]


boiler = facets([(206, 498), (260, 510), (340, 510), (394, 498)], [(166, 668), (245, 690), (355, 690), (434, 668)])
spout = path("M172,246 L104,222 C112,262 146,304 186,340z", STEEL_LIGHT)
pot = facets([(165, 240), (244, 258), (356, 258), (435, 240)], [(212, 470), (264, 482), (336, 482), (388, 470)])
collar = path("M196,464 V508 Q300,542 404,508 V464 Q300,498 196,464z", STEEL) + path("M336,481 V524 Q374,518 404,508 V464 Q374,475 336,481z", STEEL_DARK) + line("M200,482 Q300,516 400,482", STEEL_LIGHT, 5)
lid = facets([(258, 172), (278, 178), (322, 178), (342, 172)], [(165, 240), (244, 258), (356, 258), (435, 240)])
lid_rim = line("M165,241 L244,259 L356,259 L435,241", COFFEE, 6)
knob = path("M282,178 L290,142 C268,122 274,92 300,92 C326,92 332,122 310,142 L318,178z", COFFEE)
handle = path("M424,254 L516,242 C548,240 560,262 554,292 L524,466 C516,494 482,488 484,462 L502,312 C503,302 496,298 486,299 L420,308z", COFFEE)
valve = disc(300, 612, 17, GOLD) + disc(300, 612, 7, COFFEE)
shine = line("M196,284 L228,440", CREAM, 9) + line("M206,546 L190,640", CREAM, 9) + line("M524,266 Q534,268 532,284 L512,400", "#8C6A5C", 7) + line("M289,112 Q292,105 300,104", "#8C6A5C", 6)
tableau("cafetiere", "La cafetière", 0, 0, 1, [
    ("Le mur et la table", "Le mur rouge et ses larges rayures, puis la table crème, au scotch de masquage.", red_wall + cream_table),
    ("Le bas de la cafetière", "L’ombre, puis trois faces : gris clair, gris moyen, gris foncé.", pot_shadow + "".join(boiler)),
    ("Le haut", "Le bec, puis les trois mêmes gris. L’anneau cache le raccord.", spout + "".join(pot) + collar),
    ("Le couvercle", "Encore trois gris, puis un trait brun sous le couvercle.", "".join(lid) + lid_rim),
    ("La poignée", "La poignée et le bouton en brun café, chacun d’une seule forme.", handle + knob),
    ("La lumière", "Un point doré sur le bas, puis quelques traits clairs.", valve + shine),
], cream_table + spout + handle + "".join(boiler) + "".join(pot) + collar + "".join(lid) + knob + valve)

# 5. Les spaghettis
p = parts(g.pasta)
pink_cloth = band(600, 800, 600, 900, CREAM) + "".join(band(x, 800, 100, 900, BLUSH) for x in (600, 800, 1000))
tableau("spaghettis", "Les spaghettis", 600, 884, 1, [
    ("La nappe", "Fond crème. Une fois sec, trois larges rayures roses, au scotch de masquage.", pink_cloth),
    ("L’assiette", "Un rond crème de 12 cm, son ombre, puis le cercle bleu.", "".join(p[:3])),
    ("Les pâtes", "Un rond ocre. Dessus, des boucles jaunes au pinceau rond : laissez voir l’ocre entre elles.", "".join(p[3:-6])),
    ("La sauce", "Une tache rouge, plus foncée en bas, plus claire en haut.", "".join(p[-6:-3])),
    ("Le basilic", "Trois feuilles, moitié vert foncé, moitié olive.", "".join(p[-3:])),
    ("La fourchette", "Décalquez-la, puis peignez-la en gris-bleu avec son ombre.", g.fork),
], p[1] + p[2] + p[3] + "".join(p[-6:]) + g.fork)

# 6. Le spritz : un seul verre, au centre
GLASS, AMBER, ORANGE = "#7F9AD0", "#F0A85A", "#E58A35"
wall_blue, table = band(0, 0, 600, 640, COBALT), band(0, 630, 600, 170, BLUSH)
glass_shadow = oval(352, 712, 138, 17, "#DE8F87")
bowl = path("M208,150 C166,250 172,384 288,432 H312 C428,384 434,250 392,150z", GLASS)
stem = path("M286,428 H314 C304,452 304,600 306,656 C308,682 322,692 344,698 H256 C278,692 292,682 294,656 C296,600 296,452 286,428z", GLASS) + oval(300, 702, 92, 15, GLASS)
rim = oval(300, 150, 92, 15, "#5A79BD")
liquid = path("M198,245 C190,326 212,384 291,414 H309 C388,384 410,326 402,245z", ORANGE)
liquid_dark = path("M402,245 C410,326 388,384 309,414 H291 C350,384 370,326 366,245z", TOMATO)
surface = oval(300, 245, 102, 16, AMBER)


def cube(x, y, turn, size):
    """Un glaçon vu de trois quarts : le dessus, un côté clair, un côté foncé."""
    return at(x, y, turn, path("M0,-46 L48,-22 L0,2 L-48,-22z", CREAM) + path("M-48,-22 L0,2 V56 L-48,32z", "#F7C48C") + path("M48,-22 L0,2 V56 L48,32z", "#EF7F62"), size)


ice_cubes = cube(258, 254, -8, .74) + cube(318, 306, 12, .66)
SLICE = lambda inside: at(398, 130, 16, inside, .5, .8)
slice_edge, slice_rind = SLICE(disc(-26, 0, 98, GOLD)), SLICE(disc(0, 0, 98, ORANGE))
slice_pith = SLICE(disc(0, 0, 82, CREAM))
slice_segments = SLICE("".join(at(0, 0, a, path("M0,-10 L-24,-64 Q0,-80 24,-64z", ORANGE)) for a in range(0, 360, 45)))
gleams = line("M206,268 C200,322 212,362 240,388", CREAM, 7) + line("M238,701 Q258,709 288,710", CREAM, 5) + line("M300,470 V640", CREAM, 4)
tableau("aperitif", "Le spritz", 0, 0, 1, [
    ("Le mur et la table", "Le mur en bleu cobalt, puis la table rose, séparés au scotch de masquage.", wall_blue + table),
    ("Le verre", "L’ombre, puis le verre en bleu clair : le ballon, la tige et le pied.", glass_shadow + stem + bowl + rim),
    ("La boisson", "L’orange, son côté droit rouge, puis l’ovale plus clair de la surface.", liquid + liquid_dark + surface),
    ("Les glaçons", "Deux cubes : le dessus crème, un côté clair, un côté corail.", ice_cubes),
    ("La tranche d’orange", "Un ovale penché, pas un rond : c’est ce qui donne la perspective.", slice_edge + slice_rind + slice_pith + slice_segments),
    ("La lumière", "Trois traits crème : sur le ballon, la tige et le pied.", gleams),
], table + stem + bowl + rim + liquid + liquid_dark + surface + ice_cubes + slice_edge + slice_rind + slice_pith + slice_segments)

# En réserve : les citrons, dans une coupe rayée bleu et crème
LEMON, LEMON_SHADE = "#FFD21C", "#F2A20C"


def big_lemon(x, y, turn, size=1.0):
    """Un corps bien rond, un petit bout de chaque côté, une ombre fine en bas."""
    return at(x, y, turn, path("M-112,2 C-104,-14 -96,-16 -88,-30 C-66,-84 58,-86 86,-32 C94,-18 108,-20 120,-8 Q128,2 118,12 C104,20 96,18 86,34 C58,86 -66,84 -88,32 C-96,18 -112,18 -112,2z", LEMON)
              + path("M-90,28 C-50,62 50,58 98,18 C92,22 90,28 86,34 C58,86 -66,84 -90,28z", LEMON_SHADE) + line("M-56,-36 Q-34,-56 0,-57", CREAM, 10), size)


CUP = "M66,440 C78,560 170,632 300,632 C430,632 522,560 534,440z"
cup_shadow = oval(340, 712, 190, 22, DARK_TOMATO)
cup = path("M262,620 H338 L372,712 H228z", CREAM) + path(CUP, CREAM)
cup_band = path("M71,474 H529 C526,494 520,512 512,528 H88 C80,512 74,494 71,474z", COBALT)
cup_shade = path("M534,440 C522,560 430,632 300,632 C396,612 452,550 460,440z", "#E8CFAE") + path("M312,620 H338 L372,712 H338z", "#E8CFAE") + path("M458,474 H529 C526,494 520,512 512,528 H441 C450,510 456,492 458,474z", "#1D3775")
fruit = [blade(330, 206, -34, 1.2), blade(276, 210, 206, 1.1), big_lemon(304, 282, -12, 1.16), big_lemon(182, 382, 16, 1.06), big_lemon(420, 378, -18, 1.06)]
tableau("citrons", "Les citrons", 0, 0, 1, [
    ("Le mur et la table", "Le mur rose, puis la table rouge, séparés au scotch de masquage.", band(0, 0, 600, 800, BLUSH) + band(0, 650, 600, 150, TOMATO)),
    ("Les citrons", "Deux feuilles, puis trois gros citrons jaunes avec leur ombre ocre.", "".join(fruit)),
    ("La coupe", "Une demi-lune crème et son pied, qui cachent le bas des citrons.", cup_shadow + cup),
    ("La bande bleue", "Une seule large bande bleu cobalt, puis l’ombre à droite.", cup_band + cup_shade),
], band(0, 650, 600, 150, TOMATO) + "".join(fruit) + cup + cup_band)

if __name__ == "__main__":
    names = {"femme-au-chapeau": "La femme au chapeau", "fenetre-sur-la-mer": "La fenêtre sur la mer", "coquelicots": "Les coquelicots", "cafetiere": "La cafetière", "spaghettis": "Les spaghettis", "aperitif": "Le spritz"}
    last = {n: re.findall(r"<svg.*?</svg>", (HERE / f"{n}.html").read_text("utf-8"), re.S)[-1].replace('width="186"', 'width="290"') for n in names}
    page = HERE / "ensemble-dolce-vita.html"
    page.write_text("<!doctype html><meta charset='utf-8'><title>Dolce vita</title><style>body{margin:0;width:1100px;background:#EADFCF;font-family:Didot,Georgia,serif;color:#261517;text-align:center}svg{display:block;box-shadow:3px 4px 5px #0004,12px 18px 26px #0003}"
                    "h1{font-size:58px;font-weight:400;margin:0;padding-top:34px}p{margin:4px 0 34px;font-size:20px}.g{display:grid;grid-template-columns:repeat(3,290px);gap:34px 50px;justify-content:center}b{display:block;font-weight:400;font-size:20px;margin-top:16px}</style>"
                    "<h1>Dolce vita</h1><p>Six tableaux italiens à peindre soi-même</p><div class='g'>" + "".join(f"<div>{last[n]}<b>{t}</b></div>" for n, t in names.items()) + "</div>", encoding="utf-8")
    photograph(page, 1100, 1130)
