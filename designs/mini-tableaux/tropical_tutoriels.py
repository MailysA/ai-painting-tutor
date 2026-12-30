"""Les 6 tutoriels « Tropical » : les textes (français ¦ anglais) et ce que chaque petite image ajoute.

Même principe que dolce_vita_tutoriels.py. Les dessins viennent de tropical_3.py, découpés en couches.
"""
import re

import tropical_3 as t
from commun import at, background, band, disc, line, mirror, oval, path
from dolce_vita_tutoriels import FLAT, TAPE, S, base, transfer, wide_stripes
from tropical import half

C = {  # clé -> (couleur visée, nom)
    "yellow": (t.YELLOW, "jaune soleil ¦ sunny yellow"), "orange": (t.ORANGE, "orange ¦ orange"), "red": (t.RED, "rouge vif ¦ bright red"), "pink": (t.PINK, "rose ¦ pink"),
    "raspberry": (t.RASPBERRY, "framboise ¦ raspberry"), "plum": (t.WINE, "prune ¦ plum"), "green": (t.GREEN, "vert profond ¦ deep green"), "leaf": (t.LEAF, "vert feuille ¦ leaf green"),
    "blue": (t.BLUE, "bleu nuit ¦ night blue"), "sky": (t.SKY, "bleu ciel ¦ sky blue"), "cream": (t.CREAM, "crème ¦ cream"), "skin": (t.SKIN, "peau dorée ¦ golden skin"),
}
LAYERS = "Superposition ¦ Layering"
TONES = "Deux tons ¦ Two tones"
LIGHT = "Rehauts ¦ Highlights"
AGAIN = "Si le crayon a disparu sous la peinture, reposez le modèle au même endroit et retracez seulement ces détails. ¦ If the paint has hidden the pencil, put the model back in place and trace only these details again."
SIGN = "Signez en bas dans un coin : votre tableau est terminé. ¦ Sign in a bottom corner: your painting is finished."
STOP = "Ces finitions sont facultatives : le tableau tient déjà sans elles. ¦ These finishing touches are optional: the painting already works without them."
TUTORIELS = []


def pieces(drawing):
    """Les éléments d'un dessin, groupes imbriqués compris."""
    out, depth, start = [], 0, 0
    for m in re.finditer(r"<g[ >]|</g>|<(?:path|circle|ellipse|rect)[^>]*/>", drawing):
        if depth == 0:
            start = m.start()
        depth += {"<g": 1, "</": -1}.get(m.group()[:2], 0)
        if depth == 0:
            out.append(drawing[start:m.end()])
    return out


def one(*shapes):
    """Dans le modèle à décalquer : plusieurs morceaux peints d'un seul tenant, avec un seul contour."""
    return "<!--one-->" + "".join(shapes) + "<!--/one-->"


def tutoriel(slug, title, subject, level, reasons, colours, where, texts, model, steps):
    TUTORIELS.append(dict(slug=slug, title=title, subject=subject, difficulty=level, reasons=reasons, level="beginner" if level < 3 else "intermediate", colours=colours.split(), where=where,
                          texts=texts, steps=steps, frame=(0, 0, 1), model="".join(model), C=C, collection="tropical"))


# ---------------------------------------------------------------- 1. Le voilier

b, f = pieces(t.boat), pieces(t.FINISH["Le voilier"])
mast, sail_left, sail_right, hull = b[2:6]
tutoriel("voilier", "Le voilier ¦ The sailing boat", "Un voilier devant un grand soleil rouge ¦ A sailing boat in front of a large red sun", 1,
    ["Deux voiles, une coque, un rond : des formes très simples. ¦ Two sails, a hull, a circle: very simple shapes.", "Presque pas de détails. ¦ Hardly any detail."], "pink red plum blue sky cream yellow orange raspberry",
    dict(pink="le ciel ¦ the sky", red="le soleil ¦ the sun", plum="la coque et le mât ¦ the hull and the mast", blue="la mer ¦ the sea", sky="l'eau au premier plan ¦ the water in front", cream="la voile de gauche ¦ the left sail", yellow="la voile de droite ¦ the right sail", orange="son ombre ¦ its shadow", raspberry="le fanion ¦ the flag"),
    dict(composition="Un grand bateau au centre, juste devant le soleil. ¦ A large boat in the centre, right in front of the sun.", foreground="La mer, en deux bleus. ¦ The sea, in two blues.", middle="Le voilier. ¦ The sailing boat.", background="Le ciel rose et le soleil. ¦ The pink sky and the sun.", light="La lumière vient de la gauche. ¦ Light comes from the left.",
         shadows="Une bande orange sur la voile jaune. ¦ An orange band on the yellow sail.", harmony="Les voiles claires se détachent sur le soleil rouge. ¦ The pale sails stand out against the red sun.", details="Un mât bien droit. ¦ A perfectly straight mast."),
    [b[1], sail_left, sail_right, hull, b[6], b[7], f[0], f[1]],
    [base("pink", "rose", "pink", b[0]), transfer(False, "le voilier et le soleil", "the boat and the sun"),
     S("Le soleil ¦ The sun", "Un grand rond rouge qui porte tout le tableau. ¦ A large red circle that carries the whole painting.", "Au centre : 10,7 cm de large. ¦ In the centre: 10.7 cm across.", "round", FLAT, "red", [("Un grand rond rouge ¦ A large red circle", b[1])],
       ["Vérifiez le contour avec un bol d'environ 10,5 cm. ¦ Check the outline with a bowl about 10.5 cm wide.", "Peignez d'abord le bord, puis remplissez, y compris derrière les voiles. ¦ Paint the edge first, then fill it in, including behind the sails.", "Passez deux couches et laissez bien sécher. ¦ Give it two coats and let it dry well."],
       "Un soleil rond et uni. ¦ A round, even sun.", ["Tournez la toile plutôt que la main : le rond sera plus régulier. ¦ Turn the canvas rather than your hand: the circle will be smoother."], "fully_dry"),
     S("Les voiles ¦ The sails", "Deux grands triangles aux bords un peu bombés. ¦ Two large triangles with slightly rounded edges.", "De chaque côté du mât, sur 10 cm de haut. ¦ On both sides of the mast, 10 cm high.", "flat", FLAT, "cream yellow", [("La voile crème ¦ The cream sail", sail_left), ("La voile jaune ¦ The yellow sail", sail_right)],
       ["Reposez le modèle et retracez les voiles, qui ont disparu sous le rouge. ¦ Put the model back and trace the sails again: the red has hidden them.", "Peignez d'abord les deux voiles en blanc : le rouge ne se verra plus dessous. ¦ Paint both sails white first: the red will not show through.", "Une fois sec, peignez celle de gauche en crème et celle de droite en jaune soleil. ¦ Once dry, paint the left one cream and the right one sunny yellow.", "Laissez 9 mm entre les deux pour le mât. ¦ Leave 9 mm between them for the mast."],
       "Deux voiles claires, bien visibles sur le soleil. ¦ Two pale sails, clearly visible against the sun.", ["Sans la couche de blanc, le crème devient rose : ne la sautez pas. ¦ Without the white coat the cream turns pink: do not skip it."]),
     S("La coque et le mât ¦ The hull and the mast", "Assembler le bateau. ¦ Put the boat together.", "Sous les voiles, 10,8 cm de large. ¦ Below the sails, 10.8 cm wide.", "round", FLAT, "plum", [("La coque ¦ The hull", hull), ("Le mât ¦ The mast", mast)],
       ["Peignez la coque en prune, en deux couches. ¦ Paint the hull plum, in two coats.", "Tracez le mât d'un seul geste, de haut en bas. Deux bandes de scotch de masquage peuvent vous guider. ¦ Paint the mast in one stroke, top to bottom. Two strips of masking tape can guide you."],
       "Un bateau complet, bien d'aplomb. ¦ A complete, upright boat.", ["Le bas de la coque peut être irrégulier : la mer le couvrira. ¦ The bottom of the hull can be uneven: the sea will cover it."], "touch_dry", ["masking_tape"]),
     S("La mer ¦ The sea", "Deux bandes bleues, et le bateau flotte. ¦ Two blue bands, and the boat floats.", "Les 5 derniers centimètres. ¦ The last 5 centimetres.", "flat", TONES, "blue sky", [("La mer bleu nuit ¦ The night blue sea", b[6]), ("L'eau plus claire devant ¦ The lighter water in front", b[7])],
       ["Collez du scotch de masquage à 5 cm du bas, par-dessus la coque bien sèche. ¦ Stick masking tape 5 cm from the bottom, across the fully dry hull.", "Peignez la mer en bleu nuit et retirez le scotch. ¦ Paint the sea night blue and peel off the tape.", "Une fois sec, peignez une bande bleu ciel en bas, avec un bord souple. ¦ Once dry, paint a sky blue band at the bottom with a soft edge."],
       "Une ligne d'eau nette, qui coupe le bas de la coque. ¦ A crisp waterline that cuts the bottom of the hull.", ["N'ajoutez pas de vaguelettes : les deux bleus suffisent. ¦ Do not add little waves: the two blues are enough."], "touch_dry", ["masking_tape"]),
     S("L'ombre de la voile ¦ The shadow on the sail", "Gonfler la voile avec une seule bande. ¦ Fill the sail with wind using a single band.", "Le bord droit de la voile jaune. ¦ The right edge of the yellow sail.", "round", TONES, "orange", [("Une bande orange à droite ¦ An orange band on the right", f[0])],
       ["Peignez une bande orange le long du bord droit, large en bas et fine en haut. ¦ Paint an orange band along the right edge, wide at the bottom and thin at the top.", "Gardez un bord net, sans mélanger. ¦ Keep a clean edge, without blending."],
       "Une voile qui paraît gonflée par le vent. ¦ A sail that looks full of wind.", ["Une bande trop large mange le jaune : gardez-la fine en haut. ¦ A band that is too wide swallows the yellow: keep it thin at the top."]),
     S("Les finitions ¦ Finishing touches", "Un fanion et une ligne claire. ¦ A flag and a pale line.", "Le haut du mât, puis la coque. ¦ The top of the mast, then the hull.", "detail", LIGHT, "raspberry plum cream", [("Le fanion framboise ¦ The raspberry flag", f[1] + f[2]), ("Une ligne crème sur la coque ¦ A cream line on the hull", f[3])],
       ["Peignez un petit triangle framboise en haut du mât. ¦ Paint a small raspberry triangle at the top of the mast.", "Tracez une ligne crème le long de la coque, en un seul passage. ¦ Paint a cream line along the hull in a single pass.", STOP, SIGN],
       "Un voilier net et lumineux. ¦ A crisp, bright sailing boat.", ["Une ligne tremblée se corrige avec un peu de prune, une fois sèche. ¦ A wobbly line can be fixed with a little plum once it is dry."])])

# ---------------------------------------------------------------- 2. La papaye

RED_HEART, SHADE = "M0,-110 C50,-66 76,30 66,102 C56,168 24,184 0,184 C-24,184 -56,168 -66,102 C-76,30 -50,-66 0,-110z", "M0,-110 C50,-66 76,30 66,102 C56,168 24,184 0,184 C44,140 50,20 0,-110z"
SEEDS = ((0, -10, 0), (-24, 34, 20), (24, 38, -20), (0, 74, 0), (-34, 92, 20), (34, 96, -20), (0, 134, 0))


def fruit(inside):
    return at(300, 412, 18, inside, 1.36)


b = pieces(t.papaya)
rind, flesh, heart, heart_shade = fruit(path(half, t.YELLOW)), fruit(at(0, 0, 0, path(half, t.ORANGE), .86)), fruit(path(RED_HEART, t.RED)), fruit(path(SHADE, t.RASPBERRY))
seeds = fruit("".join(oval(x, y, 15, 19, t.WINE, a) for x, y, a in SEEDS))
gleam, glints = fruit(line("M-119,30 C-128,84 -116,130 -92,164", t.CREAM, 7)), fruit("".join(oval(x - 5, y - 6, 3, 5, t.PINK) for x, y, _ in SEEDS))
tutoriel("papaye", "La papaye ¦ The papaya", "Une demi-papaye sur un fond rose et vert ¦ Half a papaya on a pink and green background", 1,
    ["Des formes emboîtées, de la plus grande à la plus petite. ¦ Nested shapes, from the largest to the smallest.", "Presque pas de détails. ¦ Hardly any detail."], "pink green raspberry yellow orange red plum cream",
    dict(pink="le bas du fond ¦ the lower background", green="le haut du fond ¦ the upper background", raspberry="les ombres ¦ the shadows", yellow="la peau ¦ the skin", orange="la chair ¦ the flesh", red="le cœur ¦ the heart", plum="les graines ¦ the seeds", cream="l'éclat ¦ the highlight"),
    dict(composition="Un seul fruit, en grand et penché. ¦ A single fruit, large and tilted.", foreground="La papaye. ¦ The papaya.", middle="Son ombre framboise. ¦ Its raspberry shadow.", background="Deux couleurs séparées par une courbe. ¦ Two colours split by a curve.", light="La lumière vient de la gauche. ¦ Light comes from the left.",
         shadows="L'ombre est une simple forme framboise, à droite. ¦ The shadow is a simple raspberry shape on the right.", harmony="Le vert met en valeur l'orange et le rose. ¦ Green sets off the orange and pink.", details="Des bandes d'une largeur régulière autour du fruit. ¦ Bands of even width around the fruit."),
    [b[1], b[2], rind, flesh, heart, heart_shade, seeds],
    [base("pink", "rose", "pink", b[0]), transfer(False, "la papaye et la courbe du fond", "the papaya and the background curve"),
     S("Le vert du fond ¦ The green background", "Couper le fond en deux avec une grande courbe. ¦ Split the background with one large curve.", "La moitié du haut. ¦ The upper half.", "flat", FLAT, "green", [("Le haut en vert profond ¦ The top in deep green", b[1])],
       ["Suivez la courbe avec le bord du pinceau plat, en un seul geste lent. ¦ Follow the curve with the edge of the flat brush in one slow movement.", "Remplissez vers le haut, en contournant la papaye. ¦ Fill upwards, going around the papaya.", "Passez une deuxième couche : le rose est très visible sous le vert. ¦ Add a second coat: pink shows easily through green."],
       "Deux grandes zones de couleur. ¦ Two large areas of colour.", ["Si vous débordez sur le fruit, laissez : la suite le couvrira. ¦ If you go over the fruit, leave it: the next steps will cover it."]),
     S("L'ombre ¦ The shadow", "Poser le fruit, sans aucun dégradé. ¦ Ground the fruit without any blending.", "À droite et sous la papaye. ¦ To the right of and below the papaya.", "round", FLAT, "raspberry", [("Une grande forme framboise ¦ A large raspberry shape", b[2])],
       ["Peignez la forme de l'ombre en framboise, en deux couches. ¦ Paint the shadow shape raspberry, in two coats.", "Débordez un peu sous la papaye : il ne restera pas de trou entre les deux. ¦ Go slightly under the papaya: no gap will be left between the two."],
       "Une ombre colorée, jamais grise. ¦ A coloured shadow, never grey.", ["N'ajoutez pas de noir : l'ombre perdrait sa couleur. ¦ Do not add black: the shadow would lose its colour."]),
     S("La peau ¦ The skin", "La forme entière du fruit. ¦ The full shape of the fruit.", "Au centre, sur 15 cm de haut. ¦ In the centre, 15 cm high.", "round", FLAT, "yellow", [("Toute la papaye en jaune ¦ The whole papaya in yellow", rind)],
       ["Commencez par une couche de blanc si le vert se voit trop. ¦ Start with a coat of white if the green shows too much.", "Peignez toute la papaye en jaune soleil, en deux couches. ¦ Paint the whole papaya sunny yellow, in two coats.", "Lissez le bord extérieur : c'est lui que l'on verra. ¦ Smooth the outer edge: that is the part that will show."],
       "Une grande goutte jaune, lisse. ¦ A large, smooth yellow drop.", ["Un jaune trop liquide laisse voir le fond : gardez-le crémeux. ¦ Runny yellow lets the background through: keep it creamy."]),
     S("La chair ¦ The flesh", "Une deuxième goutte, plus petite. ¦ A second, smaller drop.", "À l'intérieur du jaune. ¦ Inside the yellow.", "round", LAYERS, "orange", [("La chair orange ¦ The orange flesh", flesh)],
       ["Attendez que le jaune soit sec. ¦ Wait until the yellow is dry.", "Peignez l'intérieur en orange, en laissant environ 7 mm de jaune tout autour. ¦ Paint the inside orange, leaving about 7 mm of yellow all around."],
       "Une bande jaune régulière autour de l'orange. ¦ An even yellow band around the orange.", ["Une bande trop fine d'un côté se corrige avec un peu de jaune. ¦ A band that is too thin on one side can be fixed with a little yellow."]),
     S("Le cœur ¦ The heart", "Creuser le fruit avec deux tons. ¦ Hollow out the fruit with two tones.", "Le milieu du fruit. ¦ The middle of the fruit.", "round", TONES, "red raspberry", [("Le cœur rouge ¦ The red heart", heart), ("Le côté droit en framboise ¦ The right side in raspberry", heart_shade)],
       ["Peignez le cœur en rouge vif. ¦ Paint the heart bright red.", "Une fois sec, peignez un croissant framboise sur la droite. ¦ Once dry, paint a raspberry crescent on the right."],
       "Un cœur qui paraît creux. ¦ A heart that looks hollow.", ["Gardez la pointe du haut bien fine : elle donne son allure au fruit. ¦ Keep the top point fine: it gives the fruit its look."]),
     S("Les graines ¦ The seeds", "Sept grosses graines, pas plus. ¦ Seven large seeds, no more.", "Sur le cœur rouge. ¦ On the red heart.", "round", LAYERS, "plum", [("Sept ovales prune ¦ Seven plum ovals", seeds)],
       ["Posez chaque graine en appuyant le pinceau rond, puis en le soulevant. ¦ Place each seed by pressing the round brush, then lifting it.", "Inclinez-les un peu dans des sens différents. ¦ Tilt them slightly in different directions."],
       "Des graines bien séparées, faciles à peindre. ¦ Well-spaced seeds that are easy to paint.", ["Laissez du rouge entre elles : collées, elles font une tache. ¦ Leave red between them: touching seeds turn into a blot."]),
     S("Les finitions ¦ Finishing touches", "Rendre le fruit brillant. ¦ Make the fruit shine.", "Le bord gauche et les graines. ¦ The left edge and the seeds.", "detail", LIGHT, "cream pink", [("Un trait crème à gauche ¦ A cream stroke on the left", gleam), ("Un point rose par graine ¦ One pink dot per seed", glints)],
       ["Tracez un seul trait courbe crème sur la peau, à gauche. ¦ Paint a single curved cream stroke on the skin, on the left.", "Avec le bout du manche, posez un point rose en haut de chaque graine. ¦ With the handle tip, place a pink dot at the top of each seed.", STOP, SIGN],
       "Un fruit juteux et des graines luisantes. ¦ A juicy fruit with glossy seeds.", ["Tous les points sont du même côté : la lumière vient de là. ¦ Every dot sits on the same side: that is where the light comes from."])])

# ---------------------------------------------------------------- 3. Le flamant

b, f = pieces(t.flamingo), pieces(t.FINISH["Le flamant"])
leaf_dark, leaf_light, leaf_vein = (at(60, 830, 8, x) for x in pieces(b[3][b[3].index(">") + 1:-4]))
tutoriel("flamant", "Le flamant ¦ The flamingo", "Un flamant rose devant un grand soleil jaune ¦ A flamingo in front of a large yellow sun", 2,
    ["Une seule courbe à réussir : le cou. ¦ Only one curve to get right: the neck.", "De grandes zones de couleur unie. ¦ Large areas of flat colour."], "orange yellow red pink green leaf plum cream raspberry",
    dict(orange="le ciel ¦ the sky", yellow="le soleil ¦ the sun", red="le sol et l'aile ¦ the ground and the wing", pink="le flamant ¦ the flamingo", green="la feuille ¦ the leaf", leaf="son côté clair ¦ its light side", plum="le bout du bec et l'œil ¦ the beak tip and the eye", cream="le bec et les éclats ¦ the beak and highlights", raspberry="les plumes ¦ the feathers"),
    dict(composition="Le cou dessine un grand S devant le soleil. ¦ The neck draws a large S in front of the sun.", foreground="Le flamant et la feuille. ¦ The flamingo and the leaf.", middle="Le sol rouge. ¦ The red ground.", background="Le ciel orange et le soleil. ¦ The orange sky and the sun.", light="Une lumière de coucher de soleil. ¦ Sunset light.",
         shadows="Aucune ombre : des aplats. ¦ No shadows: flat shapes.", harmony="Rose, orange et rouge, réveillés par une seule feuille verte. ¦ Pink, orange and red, lifted by a single green leaf.", details="La courbe du cou, de la même épaisseur partout. ¦ The curve of the neck, equally thick all along."),
    [b[1], b[2], leaf_dark, leaf_vein, one(b[4], b[6], b[7]), b[5], b[8], b[9], b[10]],
    [base("orange", "orange", "orange", b[0]), transfer(False, "le flamant, le soleil et la feuille", "the flamingo, the sun and the leaf"),
     S("Le soleil ¦ The sun", "Le grand rond qui met le cou en valeur. ¦ The large circle that shows off the neck.", "Au centre : 12,5 cm de large. ¦ In the centre: 12.5 cm across.", "flat", FLAT, "yellow", [("Un grand rond jaune ¦ A large yellow circle", b[1])],
       ["Peignez le bord du rond au pinceau rond, puis remplissez au pinceau plat. ¦ Paint the edge of the circle with the round brush, then fill it with the flat brush.", "Peignez aussi l'intérieur du cou : le rose le couvrira. ¦ Paint across the neck too: the pink will cover it.", "Passez deux couches. ¦ Give it two coats."],
       "Un rond net sur le ciel orange. ¦ A crisp circle on the orange sky.", ["Une petite assiette de 12,5 cm aide à corriger le contour. ¦ A small 12.5 cm plate helps to correct the outline."]),
     S("Le sol ¦ The ground", "Donner une base au tableau. ¦ Give the painting a base.", "Les 4 derniers centimètres. ¦ The last 4 centimetres.", "flat", FLAT, "red", [("Une bande rouge souple ¦ A soft red band", b[2])],
       ["Peignez le bas en rouge vif, avec un bord légèrement courbe. ¦ Paint the bottom bright red with a slightly curved edge.", "Continuez sur les côtés de la toile. ¦ Carry it onto the sides of the canvas."],
       "Un sol rouge, bien opaque. ¦ A solid red ground.", ["Laissez bien sécher : du rouge humide salirait le rose. ¦ Let it dry well: wet red would dirty the pink."], "fully_dry"),
     S("Le flamant ¦ The flamingo", "Le corps, le cou et la tête, d'une seule couleur. ¦ Body, neck and head in a single colour.", "Du bas à droite jusqu'au soleil. ¦ From the lower right up to the sun.", "round", FLAT, "pink", [("Le corps ¦ The body", b[4]), ("Le cou en S et la tête ¦ The S-shaped neck and the head", b[6] + b[7])],
       ["Commencez par le corps, en deux couches. ¦ Start with the body, in two coats.", "Pour le cou, tirez de longs traits qui suivent la courbe : environ 2 cm de large. ¦ For the neck, pull long strokes that follow the curve: about 2 cm wide.", "Finissez par la tête, un ovale au bout du cou. ¦ Finish with the head, an oval at the end of the neck."],
       "Une silhouette rose d'un seul tenant. ¦ A pink silhouette in one piece.", ["Un cou qui maigrit au milieu semble cassé : gardez la même largeur. ¦ A neck that thins in the middle looks broken: keep the width even."]),
     S("L'aile ¦ The wing", "Une forme rouge et deux arcs. ¦ One red shape and two arcs.", "En bas à droite. ¦ At the lower right.", "round", LAYERS, "red raspberry", [("La forme rouge ¦ The red shape", b[5]), ("Deux arcs framboise ¦ Two raspberry arcs", f[0] + f[1])],
       ["Peignez l'aile en rouge vif. ¦ Paint the wing bright red.", "Une fois sec, tracez deux arcs framboise qui suivent son bord. ¦ Once dry, paint two raspberry arcs that follow its edge."],
       "Des plumes suggérées en deux gestes. ¦ Feathers suggested in two strokes.", ["Deux arcs suffisent : ne dessinez pas chaque plume. ¦ Two arcs are enough: do not draw every feather."]),
     S("La feuille ¦ The leaf", "Une touche fraîche au milieu des couleurs chaudes. ¦ A cool note among the warm colours.", "En bas à gauche, sur 8 cm. ¦ At the lower left, 8 cm tall.", "round", TONES, "green leaf cream", [("Toute la feuille en vert profond ¦ The whole leaf in deep green", leaf_dark), ("La moitié droite plus claire, puis la nervure ¦ The right half lighter, then the vein", leaf_light + leaf_vein)],
       ["Peignez toute la feuille en vert profond. ¦ Paint the whole leaf deep green.", "Une fois sec, peignez la moitié droite en vert feuille. ¦ Once dry, paint the right half leaf green.", "Tracez la nervure crème d'un seul trait, au pinceau détail. ¦ Paint the cream vein in one stroke with the detail brush."],
       "Une feuille en deux verts, bien nette. ¦ A crisp two-green leaf.", ["Du vert sur du rouge humide devient brun : attendez que le sol soit sec. ¦ Green over wet red turns brown: wait until the ground is dry."]),
     S("Le bec, l'œil et la lumière ¦ The beak, eye and light", "Les détails qui donnent vie au flamant. ¦ The details that bring the flamingo to life.", "La tête, puis le cou. ¦ The head, then the neck.", "detail", LIGHT, "cream plum", [("Le bec crème et son bout prune ¦ The cream beak and its plum tip", b[8] + b[9]), ("L'œil, la narine et un trait clair sur le cou ¦ The eye, the nostril and a light stroke on the neck", "".join(f[2:]))],
       [AGAIN, "Peignez le bec en crème, puis le bout en prune. ¦ Paint the beak cream, then its tip plum.", "Pour l'œil : un rond crème de 1 cm, un rond prune dedans, un point crème. ¦ For the eye: a 1 cm cream circle, a plum circle inside it, a cream dot.", "Ajoutez la narine et un trait crème le long du cou. ¦ Add the nostril and a cream stroke along the neck.", SIGN],
       "Un regard vif et un bec bien dessiné. ¦ A lively eye and a clear beak.", ["Pas de sourire : c'est ce qui garde le tableau élégant. ¦ No smile: that is what keeps the painting elegant."])])

# ---------------------------------------------------------------- 4. Le toucan

b, f = pieces(t.toucan), pieces(t.FINISH["Le toucan"])
tutoriel("toucan", "Le toucan ¦ The toucan", "Un toucan au grand bec orange, posé sur une branche ¦ A toucan with a large orange beak, sitting on a branch", 2,
    ["Une silhouette simple et un grand bec. ¦ A simple silhouette and a large beak.", "Quelques traits fins à la fin. ¦ A few fine lines at the end."], "yellow pink plum red green leaf cream orange raspberry",
    dict(yellow="le fond ¦ the background", pink="la forme du fond ¦ the background shape", plum="le corps ¦ the body", red="la queue et le bout du bec ¦ the tail and the beak tip", green="la branche ¦ the branch", leaf="le côté clair de la feuille ¦ the light side of the leaf", cream="la gorge ¦ the throat", orange="le bec et les pattes ¦ the beak and feet", raspberry="l'aile ¦ the wing"),
    dict(composition="L'oiseau occupe presque toute la hauteur, le bec vers la gauche. ¦ The bird fills almost the whole height, beak to the left.", foreground="La feuille et la branche. ¦ The leaf and the branch.", middle="Le toucan. ¦ The toucan.", background="Deux couleurs, jaune et rose. ¦ Two colours, yellow and pink.", light="La lumière touche le haut du bec. ¦ Light touches the top of the beak.",
         shadows="L'aile framboise donne le volume. ¦ The raspberry wing gives volume.", harmony="Le corps sombre fait éclater l'orange. ¦ The dark body makes the orange pop.", details="Le bec, avec un contour bien lisse. ¦ The beak, with a very smooth outline."),
    [b[1], b[3], b[4], b[5], b[6], b[7], b[8], b[9], f[0], one(b[10]), b[2]],
    [base("yellow", "jaune soleil", "sunny yellow", b[0]), transfer(False, "le toucan et sa branche", "the toucan and its branch"),
     S("La forme rose ¦ The pink shape", "Animer le fond sans le compliquer. ¦ Liven up the background without fuss.", "En haut à droite. ¦ At the upper right.", "flat", FLAT, "pink", [("Une grande forme souple ¦ A large soft shape", b[1])],
       ["Suivez la courbe au pinceau plat, puis remplissez jusqu'au bord. ¦ Follow the curve with the flat brush, then fill to the edge.", "Passez deux couches : le jaune se voit sous le rose. ¦ Give it two coats: yellow shows through pink."],
       "Un fond en deux couleurs. ¦ A two-colour background.", ["Le contour n'a pas besoin d'être exact : il doit être souple. ¦ The outline need not be exact: it should be soft."]),
     S("Le corps ¦ The body", "La grande silhouette sombre. ¦ The large dark silhouette.", "Au centre, à droite. ¦ In the centre, to the right.", "round", FLAT, "red plum", [("La queue rouge ¦ The red tail", b[3]), ("Le corps prune ¦ The plum body", b[4])],
       ["Peignez d'abord la queue en rouge. ¦ Paint the red tail first.", "Une fois sec, peignez le corps en prune, sans vous occuper de la gorge. ¦ Once dry, paint the body plum, ignoring the throat.", "Lissez le dos d'un long geste, de la tête à la queue. ¦ Smooth the back in one long stroke, from head to tail."],
       "Un corps en forme de goutte. ¦ A drop-shaped body.", ["Un noir pur serait trop dur : gardez la prune. ¦ Pure black would be too harsh: keep the plum."]),
     S("La feuille et la branche ¦ The leaf and the branch", "Poser l'oiseau. ¦ Give the bird somewhere to sit.", "Le quart du bas. ¦ The lower quarter.", "round", TONES, "green leaf cream", [("La feuille en deux verts et sa nervure ¦ The two-green leaf and its vein", b[2] + b[10])],
       ["Peignez la feuille et la branche en vert profond. ¦ Paint the leaf and the branch deep green.", "Une fois sec, peignez la moitié droite de la feuille en vert feuille. ¦ Once dry, paint the right half of the leaf in leaf green.", "Tracez la nervure en crème. ¦ Paint the vein in cream."],
       "Une branche souple qui traverse toute la toile. ¦ A soft branch right across the canvas.", ["Une branche parfaitement droite paraît raide : gardez la courbe. ¦ A perfectly straight branch looks stiff: keep the curve."]),
     S("La gorge et le bec ¦ The throat and the beak", "La partie la plus colorée. ¦ The most colourful part.", "En haut à gauche : le bec mesure 6,5 cm. ¦ At the upper left: the beak is 6.5 cm long.", "round", LAYERS, "cream orange red", [("La gorge crème ¦ The cream throat", b[5]), ("Le bec orange ¦ The orange beak", b[6]), ("Le bout rouge ¦ The red tip", b[7])],
       ["Peignez la gorge en crème, en trois couches fines pour cacher la prune. ¦ Paint the throat cream, in three thin coats to hide the plum.", "Peignez le bec en orange, en suivant bien la courbe du haut. ¦ Paint the beak orange, carefully following the top curve.", "Une fois sec, peignez le bout en rouge. ¦ Once dry, paint the tip red."],
       "Un grand bec lisse et lumineux. ¦ A large, smooth, bright beak.", ["Une seule couche crème épaisse craquelle : faites-en trois fines. ¦ One thick cream coat cracks: use three thin ones."]),
     S("L'aile ¦ The wing", "Donner du volume avec une seule forme. ¦ Add volume with a single shape.", "Le côté droit du corps. ¦ The right side of the body.", "round", TONES, "raspberry plum", [("L'aile framboise ¦ The raspberry wing", f[0]), ("Deux traits prune ¦ Two plum lines", f[1])],
       ["Peignez l'aile en framboise, en laissant un fin bord prune à droite. ¦ Paint the wing raspberry, leaving a thin plum edge on the right.", "Une fois sec, tracez deux plumes en prune. ¦ Once dry, paint two plum feathers."],
       "Une aile qui se détache doucement du corps. ¦ A wing that gently stands out from the body.", ["Appuyez à peine : les traits doivent rester fins. ¦ Barely press: the lines should stay thin."]),
     S("L'œil et les finitions ¦ The eye and finishing touches", "Le regard, les pattes et l'éclat du bec. ¦ The gaze, the feet and the shine on the beak.", "La tête, puis la branche. ¦ The head, then the branch.", "detail", LIGHT, "yellow plum cream orange", [("L'œil : un rond jaune, un rond prune, un point ¦ The eye: a yellow circle, a plum circle, a dot", b[8] + b[9] + f[4]), ("Le trait du bec, son éclat et les pattes ¦ The beak line, its shine and the feet", f[2] + f[3] + "".join(f[5:]))],
       [AGAIN, "Pour l'œil, faites le tour d'une pièce ou d'un bouchon de 1,6 cm. ¦ For the eye, trace around a coin or cap 1.6 cm wide.", "Tracez la ligne du bec en prune, et un trait jaune sur le dessus. ¦ Paint the beak line in plum, and a yellow stroke along the top.", "Posez trois petits traits orange sur la branche pour les pattes. ¦ Place three small orange strokes on the branch for the feet.", SIGN],
       "Un toucan attentif et bien posé. ¦ An alert toucan, firmly perched.", ["Le trait du bec ne remonte pas au bout : sinon l'oiseau sourit. ¦ Do not curve the beak line up at the end: the bird would smile."])])

# ---------------------------------------------------------------- 5. La baigneuse

b, f = pieces(t.bather), pieces(t.FINISH["La baigneuse"])
tutoriel("baigneuse", "La baigneuse ¦ The bather", "Une femme de dos, au grand chapeau, devant la mer ¦ A woman seen from behind, in a large hat, facing the sea", 3,
    ["Des formes simples, mais plusieurs couches à laisser sécher. ¦ Simple shapes, but several layers to let dry.", "Le chapeau doit être bien symétrique. ¦ The hat must be nicely symmetrical."], "pink red blue yellow skin plum raspberry orange cream",
    dict(pink="le ciel ¦ the sky", red="le soleil et le maillot ¦ the sun and the swimsuit", blue="la mer et le ruban ¦ the sea and the ribbon", yellow="le sable et le chapeau ¦ the sand and the hat", skin="la peau ¦ the skin", plum="les cheveux ¦ the hair", raspberry="les mèches ¦ the strands", orange="l'ombre du chapeau ¦ the hat's shadow", cream="les pois ¦ the dots"),
    dict(composition="Le personnage est au centre, vu de dos, devant le soleil. ¦ The figure is in the centre, seen from behind, in front of the sun.", foreground="La baigneuse et son chapeau. ¦ The bather and her hat.", middle="Le sable. ¦ The sand.", background="La mer, le ciel et le soleil. ¦ The sea, the sky and the sun.", light="La lumière vient de la gauche. ¦ Light comes from the left.",
         shadows="Une ombre orange sous le bord et à droite du chapeau. ¦ An orange shadow under the brim and on the right of the hat.", harmony="Le jaune du chapeau répond au sable, le maillot au soleil. ¦ The yellow hat echoes the sand, the swimsuit echoes the sun.", details="Le bord du chapeau, d'une seule courbe. ¦ The brim, in one single curve."),
    [b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8], b[9], *f[3:]],
    [base("pink", "rose", "pink", b[0]), transfer(False, "la baigneuse, le soleil et l'horizon", "the bather, the sun and the horizon"),
     S("Le soleil et la mer ¦ The sun and the sea", "Installer le décor. ¦ Set the scene.", "Le soleil fait 11,8 cm de large ; l'horizon est à 8,2 cm du haut. ¦ The sun is 11.8 cm wide; the horizon is 8.2 cm from the top.", "flat", TAPE, "red blue", [("Le soleil rouge ¦ The red sun", b[1]), ("La mer bleue ¦ The blue sea", b[2])],
       ["Peignez le rond entier en rouge vif : la mer couvrira la moitié du bas. ¦ Paint the whole circle bright red: the sea will cover the bottom half.", "Collez du scotch de masquage au-dessus de l'horizon et peignez la mer en bleu nuit. ¦ Stick masking tape above the horizon and paint the sea night blue.", "Retirez le scotch avant que la peinture soit complètement sèche. ¦ Peel off the tape before the paint is completely dry."],
       "Un grand demi-soleil posé sur la mer. ¦ A large half sun resting on the sea.", ["Mesurez l'horizon des deux côtés avant de coller le scotch. ¦ Measure the horizon on both sides before sticking the tape."], "touch_dry", ["masking_tape"]),
     S("Le sable ¦ The sand", "Une plage simple, en une seule courbe. ¦ A simple beach in one curve.", "Les 5 derniers centimètres. ¦ The last 5 centimetres.", "flat", FLAT, "yellow", [("Une bande jaune ¦ A yellow band", b[3])],
       ["Peignez le sable en jaune soleil, en deux couches. ¦ Paint the sand sunny yellow, in two coats.", "Passez aussi sous le personnage : la peau le couvrira. ¦ Paint under the figure too: the skin will cover it."],
       "Un décor en quatre couleurs. ¦ A setting in four colours.", ["Le jaune sur le bleu verdit : ajoutez une pointe de blanc à la première couche. ¦ Yellow over blue turns greenish: add a touch of white to the first coat."], "fully_dry"),
     S("Les épaules ¦ The shoulders", "La forme du dos. ¦ The shape of the back.", "En bas, au centre. ¦ At the bottom, in the centre.", "round", FLAT, "skin", [("Le cou et le dos ¦ The neck and back", b[4])],
       ["Peignez le cou, les épaules et le dos en une seule forme. ¦ Paint the neck, shoulders and back as one shape.", "Passez deux couches, dans le sens des épaules. ¦ Give it two coats, following the shoulders."],
       "Un dos uni, sans détail. ¦ A plain back with no detail.", ["Inutile de modeler le dos : l'aplat suffit. ¦ No need to model the back: flat colour is enough."]),
     S("Le maillot ¦ The swimsuit", "Un maillot rouge au dos creusé. ¦ A red swimsuit with a scooped back.", "Le bas du dos et les bretelles. ¦ The lower back and the straps.", "round", FLAT, "red", [("Le maillot rouge ¦ The red swimsuit", b[5])],
       ["Peignez les deux bretelles, puis reliez-les par une courbe dans le dos. ¦ Paint both straps, then join them with a curve across the back.", "Remplissez jusqu'au bas de la toile. ¦ Fill down to the bottom of the canvas."],
       "Un dos en U bien net. ¦ A clean U-shaped back.", ["Les deux bretelles doivent avoir la même largeur. ¦ Both straps should be the same width."]),
     S("Les cheveux ¦ The hair", "Une masse sombre et trois mèches. ¦ One dark mass and three strands.", "Du chapeau au milieu du dos. ¦ From the hat to the middle of the back.", "round", LAYERS, "plum raspberry", [("La masse prune ¦ The plum mass", b[6]), ("Trois mèches framboise ¦ Three raspberry strands", f[2])],
       ["Peignez toute la chevelure en prune, de haut en bas. ¦ Paint all the hair plum, from top to bottom.", "Une fois sec, tracez trois longues mèches framboise. ¦ Once dry, paint three long raspberry strands."],
       "Des cheveux longs, suggérés en trois traits. ¦ Long hair suggested in three strokes.", ["Trop de mèches brouille la forme : trois suffisent. ¦ Too many strands blur the shape: three are enough."]),
     S("Le chapeau ¦ The hat", "La vedette du tableau. ¦ The star of the painting.", "Au centre : 13 cm de large. ¦ In the centre: 13 cm wide.", "round", LAYERS, "yellow blue", [("Le bord et la calotte jaunes ¦ The yellow brim and crown", b[7] + b[8]), ("Le ruban bleu ¦ The blue ribbon", b[9])],
       ["Posez une première couche de blanc sous tout le chapeau : il couvre du rouge, du bleu et de la prune. ¦ Put down a first coat of white under the whole hat: it covers red, blue and plum.", "Peignez le bord d'une seule courbe, puis la calotte, en jaune soleil. ¦ Paint the brim in one curve, then the crown, in sunny yellow.", "Une fois sec, ajoutez le ruban bleu nuit. ¦ Once dry, add the night blue ribbon."],
       "Un grand chapeau clair qui se détache. ¦ A large pale hat that stands out.", ["Regardez la toile dans un miroir : un chapeau de travers saute aux yeux. ¦ Look at the canvas in a mirror: a lopsided hat becomes obvious."], "fully_dry"),
     S("Les finitions ¦ Finishing touches", "L'ombre du chapeau et quelques pois. ¦ The hat's shadow and a few dots.", "Le chapeau, puis le maillot. ¦ The hat, then the swimsuit.", "detail", LIGHT, "orange cream", [("L'ombre orange du chapeau ¦ The hat's orange shadow", f[0] + f[1]), ("Six pois crème ¦ Six cream dots", "".join(f[3:]))],
       [AGAIN, "Peignez l'ombre orange à droite de la calotte et sous le bord. ¦ Paint the orange shadow on the right of the crown and under the brim.", "Avec le bout du manche, posez six pois crème sur le maillot. ¦ With the handle tip, place six cream dots on the swimsuit.", STOP, SIGN],
       "Un chapeau qui prend du volume. ¦ A hat that gains volume.", ["Essayez les pois sur un papier avant de les poser. ¦ Test the dots on paper first."])])

# ---------------------------------------------------------------- 6. Le crabe

stripes = "".join(band(x, 0, 100, 800, t.CREAM) for x in (0, 200, 400))
rim, plate = disc(300, 420, 330, t.SKY), disc(300, 420, 318, t.BLUE)
limbs = mirror(t.legs + line("M214,440 C150,410 120,370 136,300", t.RED, 40) + at(138, 292, -8, t.claw, 1.08) + line("M262,392 V352", t.RED, 14))
SHELL = path("M300,376 C390,372 470,420 474,474 C470,560 390,616 300,616 C210,616 130,560 126,474 C130,420 210,372 300,376z", t.RED)
SHELL_LIGHT = path("M300,412 C366,410 424,440 432,476 C390,452 350,446 300,446 C250,446 210,452 168,476 C176,440 234,410 300,412z", t.ORANGE)
SHELL_SHADE = path("M136,508 C160,590 230,616 300,616 C370,616 440,590 464,508 C424,566 360,582 300,582 C240,582 176,566 136,508z", t.RASPBERRY)
CLAW_LIGHT = mirror(at(138, 292, -8, path("M-62,-40 C-76,-110 -56,-160 -12,-186 C-36,-136 -38,-90 -30,-20z", t.ORANGE), 1.08))
WRISTS = mirror(at(138, 292, -8, line("M-34,16 Q0,34 34,14", t.WINE, 7), 1.08))
EYES = mirror(disc(262, 346, 15, t.WINE) + disc(259, 342, 4, t.CREAM))
ANTENNAE = mirror(line("M288,376 C282,340 296,316 280,284", t.RED, 6))
DOTS = "".join(disc(x, y, 9, t.CREAM) for x, y in ((216, 510), (258, 540), (300, 512), (342, 540), (384, 510)))
RIND, PITH = disc(520, 742, 116, t.YELLOW), disc(520, 742, 90, t.CREAM)
SEGMENTS = "".join(at(520, 742, a, path("M0,-12 L-30,-74 Q0,-88 30,-74z", t.YELLOW)) for a in range(0, 360, 60))
tutoriel("crabe", "Le crabe ¦ The crab", "Un crabe rouge sur une assiette bleue, avec une rondelle de citron ¦ A red crab on a blue plate with a slice of lemon", 3,
    ["Les pinces et les pattes demandent un peu de patience. ¦ The claws and legs take a little patience.", "Le modèle à décalquer donne toute la forme. ¦ The model to trace gives you the whole shape."], "pink cream sky blue red orange raspberry yellow plum",
    dict(pink="la nappe ¦ the tablecloth", cream="les rayures et le citron ¦ the stripes and the lemon", sky="le bord de l'assiette ¦ the rim of the plate", blue="l'assiette ¦ the plate", red="le crabe ¦ the crab", orange="ses parties claires ¦ its light parts", raspberry="son ombre ¦ its shadow", yellow="le citron ¦ the lemon", plum="les yeux ¦ the eyes"),
    dict(composition="Un crabe vu de dessus, presque symétrique. ¦ A crab seen from above, almost symmetrical.", foreground="Le crabe et le citron. ¦ The crab and the lemon.", middle="L'assiette bleue. ¦ The blue plate.", background="Une nappe à larges rayures. ¦ A cloth with wide stripes.", light="La lumière vient du haut. ¦ Light comes from above.",
         shadows="Le bas de la carapace est framboise. ¦ The bottom of the shell is raspberry.", harmony="Le rouge éclate sur le bleu nuit. ¦ Red bursts out against night blue.", details="La forme des pinces. ¦ The shape of the claws."),
    [rim, plate, one(limbs, SHELL), SHELL_LIGHT, RIND, PITH, SEGMENTS],
    [base("pink", "rose", "pink", background(t.PINK)), wide_stripes(0, 0, "cream", t.CREAM, "crème", "cream", "La nappe rayée ¦ The striped cloth"), transfer(False, "l'assiette, le crabe et le citron", "the plate, the crab and the lemon"),
     S("L'assiette ¦ The plate", "Un grand rond bleu qui touche les bords de la toile. ¦ A large blue circle that touches the canvas edges.", "Presque toute la toile. ¦ Almost the whole canvas.", "flat", FLAT, "sky blue", [("Le grand rond bleu ciel ¦ The large sky blue circle", rim), ("L'intérieur bleu nuit ¦ The night blue inside", plate)],
       ["Peignez le grand rond en bleu ciel, en suivant le modèle. ¦ Paint the large circle sky blue, following the model.", "Une fois sec, peignez l'intérieur en bleu nuit en laissant un fin bord clair de 3 mm. ¦ Once dry, paint the inside night blue, leaving a thin 3 mm pale rim.", "Peignez aussi sous le crabe, puis attendez que ce soit bien sec. ¦ Paint under the crab too, then wait until it is fully dry."],
       "Une assiette unie, au bord fin. ¦ A plain plate with a thin rim.", ["Un bord irrégulier se reprend à la fin, au pinceau détail. ¦ An uneven rim can be tidied at the end with the detail brush."], "fully_dry"),
     S("Le crabe ¦ The crab", "Toute la silhouette en rouge. ¦ The whole silhouette in red.", "Au centre de l'assiette. ¦ In the centre of the plate.", "round", FLAT, "red", [("Les pattes et les pinces ¦ The legs and claws", limbs), ("La carapace ¦ The shell", SHELL)],
       ["Le crayon ne se voit plus sur le bleu : reposez le modèle, frotté à la craie blanche cette fois, et retracez le crabe. ¦ The pencil no longer shows on the blue: put the model back, rubbed with white chalk this time, and trace the crab again.", "Peignez les pattes d'un geste par patte, de la carapace vers la pointe. ¦ Paint each leg in one stroke, from the shell to the tip.", "Peignez les pinces, puis la carapace. ¦ Paint the claws, then the shell.", "Passez une deuxième couche : le bleu assombrit le rouge. ¦ Add a second coat: the blue darkens the red."],
       "Un crabe rouge d'un seul tenant. ¦ A red crab in one piece.", ["Six pattes suffisent ici : n'en ajoutez pas. ¦ Six legs are enough here: do not add more."]),
     S("L'ombre et la lumière ¦ Light and shade", "Donner du volume en deux couleurs. ¦ Add volume with two colours.", "Les pinces et la carapace. ¦ The claws and the shell.", "round", TONES, "orange raspberry", [("Les parties claires en orange ¦ The light parts in orange", SHELL_LIGHT + CLAW_LIGHT), ("Le bas de la carapace en framboise ¦ The bottom of the shell in raspberry", SHELL_SHADE)],
       ["Peignez un croissant orange en haut de la carapace et un sur chaque pince. ¦ Paint an orange crescent at the top of the shell and one on each claw.", "Peignez le bas de la carapace en framboise. ¦ Paint the bottom of the shell raspberry.", "Gardez des bords nets, sans mélanger. ¦ Keep the edges clean, without blending."],
       "Une carapace bombée. ¦ A domed shell.", ["Les deux pinces reçoivent la lumière du côté extérieur. ¦ Both claws catch the light on their outer side."]),
     S("Le citron ¦ The lemon", "Une rondelle jaune qui équilibre le rouge. ¦ A yellow slice that balances the red.", "En bas à droite, coupée par le bord. ¦ At the lower right, cut by the edge.", "round", "Quartiers ¦ Segments", "yellow cream", [("Le rond jaune ¦ The yellow circle", RIND), ("Le rond crème ¦ The cream circle", PITH), ("Six quartiers ¦ Six segments", SEGMENTS)],
       ["Peignez un rond jaune de 5,8 cm, en deux couches. ¦ Paint a 5.8 cm yellow circle, in two coats.", "Une fois sec, peignez un rond crème plus petit. ¦ Once dry, paint a smaller cream circle.", "Ajoutez six triangles jaunes aux coins arrondis. ¦ Add six yellow triangles with rounded corners."],
       "Des quartiers séparés par des traits crème. ¦ Segments separated by cream lines.", ["Ne remplissez pas les espaces entre les quartiers : ce sont eux qui font le citron. ¦ Do not fill the gaps between segments: they make the lemon."]),
     S("Les finitions ¦ Finishing touches", "Les yeux, les antennes et quelques points. ¦ The eyes, the antennae and a few dots.", "Le haut et le milieu du crabe. ¦ The top and middle of the crab.", "detail", LIGHT, "plum red cream", [("Les yeux, les antennes et les poignets ¦ The eyes, antennae and wrists", ANTENNAE + EYES + WRISTS), ("Cinq points crème ¦ Five cream dots", DOTS)],
       ["Peignez deux ronds prune au bout des tiges, avec un point crème dans chacun. ¦ Paint two plum circles at the ends of the stalks, with a cream dot in each.", "Tracez deux fines antennes rouges, puis un trait prune sous chaque pince. ¦ Paint two thin red antennae, then a plum line under each claw.", "Avec le bout du manche, posez cinq points crème sur la carapace. ¦ With the handle tip, place five cream dots on the shell.", STOP, SIGN],
       "Un crabe élégant, digne d'une affiche. ¦ An elegant crab, worthy of a poster.", ["Pas de bouche ni de sourire : le crabe garde son allure. ¦ No mouth, no smile: the crab keeps its style."])])
