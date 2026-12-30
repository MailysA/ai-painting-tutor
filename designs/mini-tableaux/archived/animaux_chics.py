"""Série « Animaux chics » : carlin, corgi, westie, cocker, chat, lapin."""
import math

from commun import (BLUE, CREAM, GREEN, HOTPINK, INK, LILAC, NAVY, OCHRE, ORANGE, PINK, RED, SKY, WHITE, YELLOW, at, background, band, daisy, disc, line, mirror, outline,
                    oval, path, sheet)


def bust(colour, top=580):
    return path(f"M84,800 C92,{top + 70} 190,{top} 300,{top} C410,{top} 508,{top + 70} 516,800z", colour)


def eyes(x, y, r=19):
    return mirror(disc(x, y, r, INK) + disc(x + 6, y - 7, r * .32, WHITE))


def fluffy(x, y, rx, ry, colour, n=18, r=34):
    """Une boule de poils : un ovale entouré de petits ronds."""
    return oval(x, y, rx, ry, colour) + "".join(disc(round(x + rx * math.cos(2 * math.pi * i / n)), round(y + ry * math.sin(2 * math.pi * i / n)), r, colour) for i in range(n))


# Carlin
FAWN = "#EFC793"
confetti = "".join(at(x, y, a, band(-20, -7, 40, 14, c, 7)) for x, y, a, c in ((60, 80, 30, RED), (170, 60, -40, YELLOW), (90, 220, 70, WHITE), (50, 360, 10, HOTPINK), (120, 480, -30, YELLOW), (440, 60, 50, HOTPINK),
                                                                       (545, 120, -20, WHITE), (480, 210, 15, YELLOW), (550, 330, 80, RED), (500, 500, 30, WHITE), (50, 600, 45, RED), (555, 620, -45, HOTPINK)))
pug = bust(FAWN) + path("M300,268 C430,268 480,350 474,440 C468,560 390,610 300,610 C210,610 132,560 126,440 C120,350 170,268 300,268z", FAWN)
pug_dark = mirror(path("M150,350 C106,350 92,420 112,470 C150,456 190,400 214,318 C190,316 166,328 150,350z", INK)) + path("M300,430 C360,430 396,470 390,520 C384,572 344,590 300,590 C256,590 216,572 210,520 C204,470 240,430 300,430z", "#3A3440")
hat = path("M300,70 L388,292 C330,316 270,316 212,292z", HOTPINK)
hat_more = "".join(disc(x, y, 13, YELLOW) for x, y in ((300, 170), (270, 226), (326, 236), (246, 282), (300, 284), (356, 280))) + disc(300, 70, 30, YELLOW)
collar = "".join(path(f"M{x},628 L{x + 28},696 L{x + 56},628z", c) for x, c in zip(range(160, 440, 56), (RED, YELLOW, WHITE, YELLOW, RED))) + line("M160,628 L440,628", BLUE, 16)
pug_face = eyes(216, 420, 27) + path("M262,462 Q300,446 338,462 Q328,496 300,500 Q272,496 262,462z", INK) + line("M300,500 L300,524 M300,524 Q276,552 248,536 M300,524 Q324,552 352,536", FAWN, 7) + line("M262,346 Q300,366 338,346 M276,376 Q300,388 324,376", OCHRE, 8)
sheet("carlin", "Carlin en fête", outline(pug + pug_dark + hat + collar), [
    ("Le fond", "Couvrez la toile de turquoise.", background(SKY)),
    ("Les confettis", "Une seule touche de pinceau plat par confetti, dans tous les sens.", confetti),
    ("Le carlin", "La tête et les épaules en beige doré.", pug),
    ("Oreilles et museau", "Deux oreilles noires qui tombent, un grand museau foncé.", pug_dark),
    ("Chapeau et collier", "Le triangle rose, puis les fanions.", hat + collar),
    ("Les détails", "Les yeux, le museau, les pois du chapeau avec le bout du manche.", hat_more + pug_face),
])

# Corgi
FUR = "#EE8A35"
arcs = "".join(disc(300, 470, r, c) for r, c in ((390, HOTPINK), (330, YELLOW), (270, SKY)))
ears = mirror(path("M150,366 C104,260 104,160 136,112 C200,140 250,210 262,300z", FUR))
corgi = bust(FUR) + path("M300,262 C400,262 470,330 482,430 C486,520 400,600 300,600 C200,600 114,520 118,430 C130,330 200,262 300,262z", FUR)
corgi_white = path("M300,262 C322,320 326,372 344,410 C400,424 432,470 414,524 C392,584 346,600 300,600 C254,600 208,584 186,524 C168,470 200,424 256,410 C274,372 278,320 300,262z", WHITE) + path("M214,800 C206,700 240,640 300,628 C360,640 394,700 386,800z", WHITE)
inner = mirror(path("M160,316 C134,250 134,200 148,168 C190,196 220,240 226,290z", PINK))
necklace = "".join(daisy(x, y, 1.15, c, h) for x, y, c, h in ((152, 662, WHITE, YELLOW), (224, 692, HOTPINK, YELLOW), (300, 704, LILAC, YELLOW), (376, 692, HOTPINK, YELLOW), (448, 662, WHITE, YELLOW)))
corgi_face = eyes(208, 400, 22) + path("M256,454 Q300,436 344,454 Q334,494 300,500 Q266,494 256,454z", INK) + path("M268,530 L332,530 C336,586 318,602 300,602 C282,602 264,586 268,530z", HOTPINK) + line("M300,500 L300,526 M300,526 Q270,552 238,526 M300,526 Q330,552 362,526", INK, 8)
sheet("corgi", "Corgi aux marguerites", outline(ears + corgi + corgi_white), [
    ("Le fond", "Couvrez la toile de bleu.", background(BLUE)),
    ("L’arc-en-ciel", "Trois grands ronds, du plus grand au plus petit : une ficelle attachée au crayon sert de compas.", arcs),
    ("Le corgi", "Oreilles, tête et épaules en orange doux.", ears + corgi),
    ("Le blanc", "La bande du front, le museau et le poitrail.", corgi_white + inner),
    ("Le collier", "Cinq marguerites, six touches de pinceau rond chacune.", necklace),
    ("Le visage", "Les yeux, la truffe et la langue.", corgi_face),
])

# Westie
sun = "".join(line(f"M-20,{y} L620,{y - 190}", "#FBDD7C", 34) for y in range(60, 1000, 100))
westie = fluffy(300, 410, 158, 158, WHITE)
shirt = bust(CREAM, 600)
shirt_lines = "".join(line(d, BLUE, 20) for d in ("M156,672 Q300,716 444,672", "M112,720 Q300,768 488,720", "M94,772 Q300,818 506,772"))
beret = path("M128,262 C110,170 220,120 330,126 C450,132 508,200 474,262 C400,232 210,232 128,262z", RED) + line("M316,130 L326,96", RED, 16)
westie_face = eyes(236, 384, 22) + oval(300, 474, 96, 66, "#EFE4D2") + path("M262,440 Q300,424 338,440 Q330,476 300,482 Q270,476 262,440z", INK) + line("M300,482 L300,502 M300,502 Q276,526 250,508 M300,502 Q324,526 350,508", INK, 8) + line("M150,262 Q300,226 452,262", "#A3152B", 12)
sheet("westie", "Westie au béret", outline(shirt + westie + beret), [
    ("Le fond", "Couvrez la toile de jaune.", background(YELLOW)),
    ("Les rayons", "Collez du scotch de masquage en biais et peignez les espaces en jaune pâle.", sun),
    ("La marinière", "Les épaules en crème, puis trois lignes bleues courbes.", shirt + shirt_lines),
    ("Le westie", "Peignez l’intérieur en blanc, puis tamponnez le tour avec une éponge ronde pour les poils.", westie),
    ("Le béret", "Une grande galette rouge posée sur la tête.", beret),
    ("Le visage", "Le museau crème, la truffe, les yeux et le bord du béret.", westie_face),
])

# Cocker
CARAMEL, BROWN = "#C9783A", "#8E4B22"
gingham = "".join(band(x, 0, 60, 800, "#CFE3C8") for x in range(0, 600, 120)) + "".join(band(0, y, 600, 60, "#CFE3C8") for y in range(0, 800, 120)) + "".join(band(x, y, 60, 60, "#6FAE7C") for x in range(0, 600, 120) for y in range(0, 800, 120))
cocker = bust(CARAMEL) + path("M300,170 C392,170 432,240 432,330 C432,400 420,450 400,500 C380,560 340,580 300,580 C260,580 220,560 200,500 C180,450 168,400 168,330 C168,240 208,170 300,170z", CARAMEL)
long_ears = mirror(path("M206,226 C140,226 96,320 82,420 C70,510 92,590 146,592 C200,590 214,500 206,420 C200,350 216,290 206,226z", BROWN))
curls = mirror(line("M118,430 q18,22 36,0 t36,0 M108,490 q18,22 36,0 t36,0 M116,546 q16,18 32,0 t32,0", CARAMEL, 8))
bow = mirror(path("M300,652 C250,596 170,592 160,626 C150,670 154,716 172,730 C214,736 264,704 300,672z", LILAC)) + disc(300, 662, 34, "#8D6BC4")
cocker_face = path("M300,410 C356,410 384,452 378,496 C370,548 334,566 300,566 C266,566 230,548 222,496 C216,452 244,410 300,410z", "#E9B27C") + eyes(236, 352, 24) + path("M256,428 Q300,408 344,428 Q334,470 300,476 Q266,470 256,428z", INK) + line("M300,476 L300,502 M300,502 Q274,530 244,508 M300,502 Q326,530 356,508", INK, 8) + mirror(line("M212,300 Q232,284 254,294", BROWN, 9) + line("M184,640 Q214,650 240,656", "#8D6BC4", 8))
sheet("cocker", "Cocker au nœud", outline(cocker + long_ears + bow), [
    ("Le fond", "Fond crème. Au scotch de masquage, des bandes vert pâle de 1,5 cm : les verticales, puis, une fois sec, les horizontales.", background(CREAM) + gingham.split('<rect x="0" y="0" width="60" height="60"')[0]),
    ("Les carreaux", "Un carré vert plus soutenu à chaque croisement.", gingham),
    ("Le cocker", "La tête et les épaules en caramel.", cocker),
    ("Les oreilles", "Deux longues gouttes brunes, puis des petites vagues pour les boucles.", long_ears + curls),
    ("Le nœud", "Deux ailes lilas et un rond plus foncé.", bow),
    ("Le visage", "Le museau clair, la truffe et les yeux.", cocker_face),
])

# Chat
heart = lambda x, y, s: at(x, y, 0, path("M0,34 C-56,-4 -40,-44 -14,-38 C-4,-36 0,-26 0,-20 C0,-26 4,-36 14,-38 C40,-44 56,-4 0,34z", PINK), s)
hearts = "".join(heart(x + (60 if row % 2 else 0), 50 + row * 116, .85) for row in range(7) for x in range(0, 601, 120))
cat = bust(INK, 570) + path("M136,150 C170,164 220,200 246,232 C280,222 320,222 354,232 C380,200 430,164 464,150 C480,230 492,300 486,390 C478,510 400,580 300,580 C200,580 122,510 114,390 C108,300 120,230 136,150z", INK)
cat_eyes = mirror(oval(214, 370, 48, 40, YELLOW) + oval(216, 370, 14, 34, INK) + disc(222, 354, 7, WHITE))
pearls = "".join(disc(x, y, 21, CREAM) for x, y in ((204, 604), (226, 638), (260, 660), (300, 668), (340, 660), (374, 638), (396, 604))) + disc(300, 712, 28, SKY)
cat_face = mirror(path("M156,204 C176,214 200,234 212,250 C190,258 170,272 156,290 C150,260 150,230 156,204z", HOTPINK) + line("M182,470 L70,446 M180,494 L74,504", CREAM, 6) + line("M168,322 L148,300 M190,314 L178,288", INK, 9)) + path("M274,444 L326,444 Q320,472 300,478 Q280,472 274,444z", HOTPINK) + line("M300,478 L300,498 M300,498 Q278,524 250,506 M300,498 Q322,524 350,506", CREAM, 7)
sheet("chat", "Chat aux perles", outline(cat + pearls), [
    ("Le fond", "Couvrez la toile de rouge.", background(RED)),
    ("Les cœurs", "Pour chaque cœur, deux touches de pinceau rond en V.", hearts),
    ("Le chat", "Toute la silhouette en noir bleuté, en deux couches.", cat),
    ("Les yeux", "Deux ovales jaunes, une fente noire, un point blanc.", cat_eyes),
    ("Le collier", "Trempez un bouchon de stylo dans la peinture crème et tamponnez sept perles.", pearls),
    ("Les détails", "Les oreilles, le nez et les moustaches au pinceau fin.", cat_face),
])

# Lapin
dots = "".join(disc(x + (75 if row % 2 else 0), 50 + row * 100, 30, YELLOW) for row in range(8) for x in range(0, 601, 150))
GREY = "#F6EADB"
rabbit_ears = mirror(path("M226,320 C170,240 140,110 178,50 C222,20 280,150 284,300z", GREY))
rabbit = path("M300,262 C396,262 448,330 448,412 C448,520 386,578 300,578 C214,578 152,520 152,412 C152,330 204,262 300,262z", GREY)
sweater = bust(GREEN, 590)
knit = "".join(line(d, PINK, 24) for d in ("M126,692 Q300,746 474,692", "M98,752 Q300,806 502,752")) + path("M206,556 Q300,580 394,556 L400,622 Q300,676 200,622z", PINK)
glasses = mirror('<circle cx="224" cy="400" r="54" fill="#3D5BC9"/>' + disc(224, 400, 38, NAVY) + line("M170,392 L150,380", BLUE, 14) + line("M204,398 L222,378", WHITE, 9)) + line("M276,394 Q300,378 324,394", BLUE, 14)
rabbit_face = mirror(path("M220,270 C186,210 172,130 190,92 C222,100 252,190 256,270z", PINK) + disc(192, 482, 24, PINK) + line("M252,486 L190,520 M250,472 L180,482", OCHRE, 5)) + path("M276,462 L324,462 Q318,488 300,492 Q282,488 276,462z", HOTPINK) + line("M300,492 L300,508 M300,508 Q282,528 260,514 M300,508 Q318,528 340,514", INK, 7) + band(286, 518, 28, 26, WHITE, 5)
sheet("lapin", "Lapin à lunettes", outline(rabbit_ears + sweater + rabbit), [
    ("Le fond", "Couvrez la toile de lilas.", background(LILAC)),
    ("Les pois", "Tamponnez avec un bouchon de gros feutre (1,5 cm), en quinconce.", dots),
    ("Le lapin", "Deux longues oreilles et une tête ronde, en blanc cassé.", rabbit_ears + rabbit),
    ("Le pull", "Les épaules en vert, puis le col et les rayures roses.", sweater + rabbit + knit),
    ("Le visage", "L’intérieur des oreilles, le nez, les joues et les dents.", rabbit_face),
    ("Les lunettes", "Deux ronds bleus (une pièce de 2 euros), puis l’intérieur bleu nuit et un reflet.", glasses),
])
