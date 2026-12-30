"""Sentences written by the backend itself (colour engine, offline course, offline analysis,
status messages, PDF export), in English and French.

Knowledge-base texts (techniques, brushes, recipe notes) are localised in knowledge/<lang>.json.
"""

from __future__ import annotations

LANGS = ("en", "fr")

_T: dict[str, dict[str, str]] = {
    # ---------------------------------------------------------------- colour engine
    "or": {"en": " or ", "fr": " ou "},
    "part": {"en": "{n} part {name}", "fr": "{n} part {name}"},
    "parts": {"en": "{n} parts {name}", "fr": "{n} parts {name}"},
    "premix": {"en": "Premix {ratio}, then add 1 part of this premix to about {per} parts Titanium White, little by little.",
               "fr": "Préparez d'abord {ratio}, puis ajoutez 1 part de ce mélange à environ {per} parts de Blanc de titane, petit à petit."},
    "tint_white": {"en": "About {per} parts Titanium White : 1 part {name} (add the colour to the white, little by little).",
                   "fr": "Environ {per} parts de Blanc de titane : 1 part {name} (ajoutez la couleur au blanc, petit à petit)."},
    "very_light": {"en": "very light", "fr": "très clair"},
    "light": {"en": "light", "fr": "clair"},
    "dark": {"en": "dark", "fr": "foncé"},
    "deep": {"en": "deep", "fr": "profond"},
    "not_reproducible": {"en": "Not reproducible with your current paints.",
                         "fr": "Impossible à reproduire avec vos peintures actuelles."},
    "would_make_possible": {"en": "Adding {names} to your palette would make this colour possible.",
                            "fr": "Ajouter {names} à votre palette rendrait cette couleur possible."},
    "would_help": {"en": "A tube {name} would bring you closer.",
                   "fr": "Un tube {name} vous en rapprocherait."},
    "tint_cast_warm": {"en": "A tiny touch of {name} gives the white its warm cast.",
                       "fr": "Une infime touche {name} donne au blanc sa nuance chaude."},
    "tint_cast_cool": {"en": "A tiny touch of {name} gives the white its cool cast.",
                       "fr": "Une infime touche {name} donne au blanc sa nuance froide."},
    "cast_warm": {"en": "A little {name} keeps the warm cast of the reference.",
                  "fr": "Un peu {name} garde la nuance chaude de la référence."},
    "cast_cool": {"en": "A little {name} keeps the cool cast of the reference.",
                  "fr": "Un peu {name} garde la nuance froide de la référence."},
    "no_white": {"en": "You have no white paint: this colour will be darker than the reference.",
                 "fr": "Vous n'avez pas de blanc : cette couleur sera plus foncée que la référence."},
    "black_olive": {"en": "Black shifts yellows toward olive green: add it in tiny amounts.",
                    "fr": "Le noir fait virer les jaunes vers le vert olive : ajoutez-le en toutes petites quantités."},
    "dulled_by": {"en": "The touch of {name} makes the colour less vivid, like in the reference.",
                  "fr": "La touche {name} rend la couleur moins vive, comme sur la référence."},
    "lighten_yellow": {"en": "Add more Primary Yellow first; white makes these colours chalky. Use a little Titanium White only for pale tints.",
                       "fr": "Ajoutez d'abord plus de Jaune primaire : le blanc rend ces couleurs crayeuses. Gardez un peu de Blanc de titane pour les teintes pâles."},
    "lighten_white": {"en": "Add Titanium White a little at a time. White also makes the colour slightly cooler and less vivid.",
                      "fr": "Ajoutez du Blanc de titane petit à petit. Le blanc rend aussi la couleur un peu plus froide et moins vive."},
    "lighten_none": {"en": "Without white you can only lighten by using a lighter paint of the same colour, or thinning it over a white canvas.",
                     "fr": "Sans blanc, vous ne pouvez éclaircir qu'avec une peinture plus claire de la même couleur, ou en la diluant sur une toile blanche."},
    "darken_neutral": {"en": "Add a tiny touch of the darkest paint in the mix (or reduce the white).",
                       "fr": "Ajoutez une infime touche de la peinture la plus foncée du mélange (ou réduisez le blanc)."},
    "darken_with": {"en": "Add a very small touch of {name}. Avoid plain black on bright colours: it makes them dull and muddy.",
                    "fr": "Ajoutez une toute petite touche {name}. Évitez le noir pur sur les couleurs vives : il les ternit et les salit."},
    "darken_none": {"en": "None of your paints can darken this colour cleanly.",
                    "fr": "Aucune de vos peintures ne peut foncer cette couleur proprement."},
    "warm_it": {"en": "To warm it, add a touch of {names}.", "fr": "Pour la réchauffer, ajoutez une touche {names}."},
    "cool_it": {"en": "To cool it, add a touch of {names}.", "fr": "Pour la refroidir, ajoutez une touche {names}."},
    "keep_temp": {"en": "Keep the mix as is: your current paints cannot shift its temperature cleanly.",
                  "fr": "Gardez le mélange tel quel : vos peintures actuelles ne peuvent pas changer sa température proprement."},
    "already_neutral": {"en": "This is already a neutral colour.", "fr": "C'est déjà une couleur neutre."},
    "desat_with": {"en": "Add a very small touch of {name} (its complementary colour), or a bit of grey.",
                   "fr": "Ajoutez une toute petite touche {name} (sa couleur complémentaire), ou un peu de gris."},
    "desat_grey": {"en": "Add a little grey (white + a touch of black) to calm the colour.",
                   "fr": "Ajoutez un peu de gris (blanc + une touche de noir) pour calmer la couleur."},
    "approx_only": {"en": "This colour cannot be matched reliably with your current paints: expect an approximation.",
                    "fr": "Cette couleur ne peut pas être reproduite de façon fiable avec vos peintures : attendez-vous à une approximation."},
    "test_swatch": {"en": "Proportions are approximate: always test the mix on a scrap of paper or the canvas edge first.",
                    "fr": "Les proportions sont approximatives : testez toujours le mélange sur un bout de papier ou le bord de la toile."},
    # ---------------------------------------------------------------- offline analysis
    "upper part": {"en": "upper part", "fr": "partie haute"},
    "middle": {"en": "middle", "fr": "milieu"},
    "lower part": {"en": "lower part", "fr": "partie basse"},
    "throughout": {"en": "throughout", "fr": "partout"},
    "mixed_colours": {"en": "mixed colours", "fr": "couleurs variées"},
    "diff_detail_1": {"en": "Very little detail: large, simple shapes.", "fr": "Très peu de détails : de grandes formes simples."},
    "diff_detail_2": {"en": "Little detail: mostly broad areas.", "fr": "Peu de détails : surtout de grandes zones."},
    "diff_detail_3": {"en": "A moderate amount of detail.", "fr": "Une quantité de détails modérée."},
    "diff_detail_4": {"en": "Lots of small shapes and sharp transitions.", "fr": "Beaucoup de petites formes et de transitions nettes."},
    "diff_detail_5": {"en": "Very dense detail all over the canvas.", "fr": "Des détails très denses sur toute la toile."},
    "diff_colours_one": {"en": "A single colour family.", "fr": "Une seule famille de couleurs."},
    "diff_colours": {"en": "{n} colour families to mix.", "fr": "{n} familles de couleurs à mélanger."},
    "mock_subject": {"en": "Reference painting (offline mode: no AI description available)",
                     "fr": "Peinture de référence (mode hors ligne : pas de description par l'IA)"},
    "mock_composition": {"en": "Composition read from colour distribution only: upper, middle and lower bands.",
                         "fr": "Composition déduite uniquement de la répartition des couleurs : bandes haute, centrale et basse."},
    "mock_foreground": {"en": "Lower part of the canvas, mainly {names}.", "fr": "Bas de la toile, surtout {names}."},
    "mock_middle": {"en": "Middle of the canvas, mainly {names}.", "fr": "Milieu de la toile, surtout {names}."},
    "mock_background": {"en": "Upper part of the canvas, mainly {names}.", "fr": "Haut de la toile, surtout {names}."},
    "mock_lighting": {"en": "The lightest areas are {name}.", "fr": "Les zones les plus claires sont {name}."},
    "mock_shadows": {"en": "The darkest areas are {name}.", "fr": "Les zones les plus sombres sont {name}."},
    "mock_relationships": {"en": "Measured from the image; configure an AI provider for a detailed description.",
                           "fr": "Mesuré sur l'image ; configurez un fournisseur d'IA pour une description détaillée."},
    "mock_techniques": {"en": "blocking in|wet-in-wet gradient|soft blending|highlights",
                        "fr": "mise en place des masses|dégradé frais dans frais|fondu doux|rehauts de lumière"},
    "order_upper": {"en": "Upper background ({names})", "fr": "Arrière-plan, partie haute ({names})"},
    "order_middle": {"en": "Middle band ({names})", "fr": "Bande du milieu ({names})"},
    "order_lower": {"en": "Lower part and foreground ({names})", "fr": "Partie basse et premier plan ({names})"},
    "order_shapes": {"en": "Main shapes", "fr": "Formes principales"},
    "order_shadows": {"en": "Shadows ({name})", "fr": "Ombres ({name})"},
    "detail_lightest": {"en": "Lightest accents", "fr": "Accents les plus clairs"},
    "detail_darkest": {"en": "Darkest accents", "fr": "Accents les plus sombres"},
    "obs_measured": {"en": "Dominant colours and their location were measured from the image.",
                     "fr": "Les couleurs dominantes et leur emplacement ont été mesurés sur l'image."},
    "obs_offline": {"en": "Subject and depth are not identified in offline mode.",
                    "fr": "Le sujet et la profondeur ne sont pas identifiés en mode hors ligne."},
    # ---------------------------------------------------------------- offline course
    "prepare_colours": {"en": "Prepare your colours: {names} (see the mixing recipes for this step).",
                        "fr": "Préparez vos couleurs : {names} (voir les recettes de mélange de cette étape)."},
    "with_brush": {"en": "With the {brush}: {tip}", "fr": "Avec le {brush} : {tip}"},
    "dry_before_next": {"en": "Let the area dry completely before the next step.",
                        "fr": "Laissez la zone sécher complètement avant l'étape suivante."},
    "hint_upper": {"en": "On your {w} × {h} cm canvas this is roughly the top {third} cm.",
                   "fr": "Sur votre toile de {w} × {h} cm, cela correspond environ aux {third} cm du haut."},
    "hint_middle": {"en": "This is roughly the central band of the canvas, between {third} and {two_thirds} cm from the top.",
                    "fr": "C'est environ la bande centrale de la toile, entre {third} et {two_thirds} cm depuis le haut."},
    "hint_lower": {"en": "This is roughly the bottom {third} cm of the canvas.",
                   "fr": "C'est environ les {third} cm du bas de la toile."},
    "s_sketch_title": {"en": "Prepare the canvas and sketch the composition", "fr": "Préparer la toile et esquisser la composition"},
    "s_sketch_obj": {"en": "Place the main shapes so everything fits on the canvas.",
                     "fr": "Placer les grandes formes pour que tout tienne sur la toile."},
    "s_sketch_area": {"en": "Whole canvas — {composition}", "fr": "Toute la toile — {composition}"},
    "s_sketch_expected": {"en": "A light, simple drawing of the big shapes. No details yet.",
                          "fr": "Un dessin léger et simple des grandes formes. Pas encore de détails."},
    "s_sketch_thirds": {"en": "Use a {w} × {h} cm canvas: it has the same proportions as the painting, so nothing is distorted. "
                              "Make very light marks at {w1} and {w2} cm across, and at {h1} and {h2} cm down, to place things.",
                        "fr": "Utilisez une toile de {w} × {h} cm : elle a les mêmes proportions que le tableau, rien n'est déformé. "
                              "Faites de très légers repères à {w1} et {w2} cm sur la largeur, et à {h1} et {h2} cm sur la hauteur, pour placer les éléments."},
    "s_sketch_only": {"en": "Sketch only these elements: {elements}.", "fr": "Esquissez seulement ces éléments : {elements}."},
    "s_paint_title": {"en": "Paint: {item}", "fr": "Peindre : {item}"},
    "s_paint_obj": {"en": "Establish {item} with its main colours.", "fr": "Poser les couleurs principales de cette zone : {item}."},
    "s_paint_expected": {"en": "{item} covered with the right colours; edges can stay rough for now.",
                         "fr": "{item} : zone couverte avec les bonnes couleurs ; les bords peuvent rester approximatifs pour l'instant."},
    "s_shadow_title": {"en": "Shadows and volumes", "fr": "Ombres et volumes"},
    "s_shadow_obj": {"en": "Give depth by placing the darkest values.", "fr": "Donner de la profondeur en posant les valeurs les plus sombres."},
    "s_shadow_expected": {"en": "The shapes start to look three-dimensional.", "fr": "Les formes commencent à prendre du volume."},
    "s_details_title": {"en": "Fine details", "fr": "Détails fins"},
    "s_details_obj": {"en": "Add the details that make this painting recognisable.",
                      "fr": "Ajouter les détails qui rendent ce tableau reconnaissable."},
    "s_details_area": {"en": "Small details", "fr": "Petits détails"},
    "s_details_expected": {"en": "The key details are in place, without overworking.",
                           "fr": "Les détails clés sont en place, sans surcharger."},
    "s_final_title": {"en": "Light and final adjustments", "fr": "Lumière et ajustements finaux"},
    "s_final_obj": {"en": "Add the brightest touches and harmonise the whole painting.",
                    "fr": "Ajouter les touches les plus lumineuses et harmoniser l'ensemble."},
    "s_final_expected": {"en": "A finished painting close to the reference, with clear light and dark accents.",
                         "fr": "Un tableau terminé proche de la référence, avec des accents clairs et sombres bien marqués."},
    "s_final_step_back": {"en": "Step back two metres and compare with the reference. Only correct what really stands out.",
                          "fr": "Reculez de deux mètres et comparez avec la référence. Ne corrigez que ce qui saute vraiment aux yeux."},
    "s_refine_title": {"en": "Refine the main shapes", "fr": "Affiner les formes principales"},
    "s_refine_obj": {"en": "Sharpen edges and add mid-sized details to the largest areas.",
                     "fr": "Préciser les contours et ajouter des détails moyens dans les grandes zones."},
    "s_refine_expected": {"en": "Shapes read clearly; transitions are smoother.",
                          "fr": "Les formes se lisent clairement ; les transitions sont plus douces."},
    # ---------------------------------------------------------------- steps built from the pictures
    "pass_1": {"en": "first layer", "fr": "première couche"},
    "pass_2": {"en": "second pass", "fr": "deuxième passe"},
    "pass_3": {"en": "third pass", "fr": "troisième passe"},
    "pass_n": {"en": "pass {n}", "fr": "passe {n}"},
    "ss_title": {"en": "{label} — {pass_name}", "fr": "{label} — {pass_name}"},
    "ss_obj_first": {"en": "Paint {label_l} as shown in this step's picture: only this area changes.",
                     "fr": "Peindre {label_l} comme sur l'image de cette étape : seule cette zone change."},
    "ss_obj_more": {"en": "Build up {label_l} over the dry previous layer, as shown in this step's picture.",
                    "fr": "Retravailler {label_l} par-dessus la couche précédente sèche, comme sur l'image de cette étape."},
    "zone_top": {"en": "Upper part of the canvas", "fr": "Haut de la toile"},
    "zone_middle": {"en": "Middle of the canvas", "fr": "Milieu de la toile"},
    "zone_bottom": {"en": "Lower part of the canvas", "fr": "Bas de la toile"},
    "zone_whole": {"en": "Most of the canvas", "fr": "La plus grande partie de la toile"},
    "side_left": {"en": "on the left", "fr": "à gauche"},
    "side_centre": {"en": "in the centre", "fr": "au centre"},
    "side_right": {"en": "on the right", "fr": "à droite"},
    "ss_where_full": {"en": "{zone}: from {y0} to {y1} cm from the top, across the whole width (about {pct}% of the canvas).",
                      "fr": "{zone} : de {y0} à {y1} cm depuis le haut, sur toute la largeur (environ {pct} % de la toile)."},
    "ss_where_part": {"en": "{zone}: from {y0} to {y1} cm from the top and from {x0} to {x1} cm from the left (about {pct}% of the canvas).",
                      "fr": "{zone} : de {y0} à {y1} cm depuis le haut et de {x0} à {x1} cm depuis la gauche (environ {pct} % de la toile)."},
    "ss_compare": {"en": "Compare this step's picture with the previous one: only the area described above changes. Leave the rest as it is.",
                   "fr": "Comparez l'image de cette étape avec la précédente : seule la zone décrite ci-dessus change. Laissez le reste tel quel."},
    "ss_layer_tip": {"en": "Do not repaint the whole area: let the previous layer show through and work on top of it once it is dry.",
                     "fr": "Ne repeignez pas toute la zone : laissez transparaître la couche précédente et travaillez par-dessus une fois sèche."},
    "ss_expected": {"en": "{label} looks like this step's picture.", "fr": "{label} : la zone ressemble à l'image de cette étape."},
    "ss_sketch_picture": {"en": "The picture shows the main contours to place: draw only these lines, very lightly.",
                          "fr": "L'image montre les grands contours à placer : tracez seulement ces lignes, très légèrement."},
    # ---------------------------------------------------------------- pipeline status
    # one-line tips shown while the tutorial is generated
    "wait_sketching": {"en": "Draw only the main lines, very lightly.", "fr": "Tracez seulement les grandes lignes, très légèrement."},
    "wait_gradient_blending": {"en": "Blend while the paint is still wet, with long strokes.", "fr": "Fondez les couleurs tant que la peinture est humide, en longs traits."},
    "wait_blocking_in": {"en": "Lay the big areas of colour first, details later.", "fr": "Posez d'abord les grandes zones de couleur, les détails ensuite."},
    "wait_soft_blending": {"en": "Soften the edge with a clean, almost dry brush.", "fr": "Adoucissez le bord avec un pinceau propre, presque sec."},
    "wait_petal_strokes": {"en": "Press, pull, then lift: one stroke makes one petal.", "fr": "Appuyez, tirez, relevez : un geste fait un pétale."},
    "wait_texture_tapping": {"en": "Tap lightly with very little paint.", "fr": "Tapotez légèrement avec très peu de peinture."},
    "wait_line_work": {"en": "Slightly thinned paint and one smooth movement.", "fr": "Peinture un peu diluée et un seul geste fluide."},
    "wait_stippling": {"en": "Brush upright, small dots side by side.", "fr": "Pinceau bien droit, petits points côte à côte."},
    "wait_highlights": {"en": "Keep the lightest touches for the very end.", "fr": "Gardez les touches les plus claires pour la fin."},
    "wait_glazing": {"en": "A thin transparent layer over dry paint.", "fr": "Une fine couche transparente sur une peinture sèche."},
    "wait_scumbling": {"en": "Rub a little light paint over a dry layer.", "fr": "Frottez un peu de peinture claire sur une couche sèche."},
    "wait_dry_brush": {"en": "Almost no paint: the canvas shows through.", "fr": "Presque pas de peinture : la toile reste visible."},
    "wait_edges": {"en": "Turn the flat brush on its edge for a crisp line.", "fr": "Tournez le pinceau plat sur la tranche pour un bord net."},
    "st_studying": {"en": "Studying your painting…", "fr": "Étude de votre peinture…"},
    "st_reconstructing": {"en": "Reconstructing a possible painting progression…",
                          "fr": "Reconstitution d'une progression possible de la peinture…"},
    "st_mixing": {"en": "Working out your colour mixes…", "fr": "Calcul de vos mélanges de couleurs…"},
    "st_writing": {"en": "Writing your lesson…", "fr": "Rédaction de votre leçon…"},
    "st_recon_down": {"en": "The reconstruction service was unavailable: the illustrations are simplified previews.",
                      "fr": "Le service de reconstitution était indisponible : les illustrations sont des aperçus simplifiés."},
    "st_offline": {"en": "Course written in offline mode (no AI provider configured).",
                   "fr": "Cours rédigé en mode hors ligne (aucun fournisseur d'IA configuré)."},
    "st_llm_down": {"en": "The AI teacher was unavailable; a simplified course was generated.",
                    "fr": "Le professeur IA était indisponible ; un cours simplifié a été généré."},
    "st_failed": {"en": "Something went wrong while preparing the course: {error}",
                  "fr": "Un problème est survenu pendant la préparation du cours : {error}"},
    # ---------------------------------------------------------------- PDF export
    "pdf_eyebrow": {"en": "ACRYLIC PAINTING COURSE", "fr": "COURS DE PEINTURE ACRYLIQUE"},
    "pdf_meta": {"en": "Level: {level}  ·  Canvas: {w} × {h} cm  ·  {n} steps  ·  {date}",
                 "fr": "Niveau : {level}  ·  Toile : {w} × {h} cm  ·  {n} étapes  ·  {date}"},
    "beginner": {"en": "beginner", "fr": "débutant"},
    "intermediate": {"en": "intermediate", "fr": "intermédiaire"},
    "pdf_original": {"en": "Original painting", "fr": "Peinture originale"},
    "pdf_paints": {"en": "Your paints", "fr": "Vos peintures"},
    "pdf_brushes": {"en": "Your brushes", "fr": "Vos pinceaux"},
    "pdf_colours": {"en": "Colours of this painting", "fr": "Couleurs de ce tableau"},
    "pdf_mixes_title": {"en": "Your colour mixes", "fr": "Vos mélanges de couleurs"},
    "pdf_mixes_lead": {"en": "One line per colour. Mix on your palette, then always test on a scrap of paper or the edge of the canvas.",
                       "fr": "Une ligne par couleur. Mélangez sur votre palette, puis testez toujours sur un bout de papier ou le bord de la toile."},
    "pdf_steps_title": {"en": "Step by step", "fr": "Étape par étape"},
    "pdf_steps_lead": {"en": "One line per step. Tick the box when a step is finished.",
                       "fr": "Une ligne par étape. Cochez la case quand une étape est terminée."},
    "col_colour": {"en": "Colour", "fr": "Couleur"},
    "col_recipe": {"en": "Paints and proportions", "fr": "Peintures et proportions"},
    "col_adjust": {"en": "Adjusting", "fr": "Ajuster"},
    "col_step": {"en": "Step", "fr": "Étape"},
    "col_canvas": {"en": "Your canvas", "fr": "Votre toile"},
    "col_where": {"en": "Where and how", "fr": "Zone et outils"},
    "col_mixes": {"en": "Mixes", "fr": "Mélanges"},
    "col_instructions": {"en": "Instructions", "fr": "Instructions"},
    "lbl_goal": {"en": "Goal", "fr": "Objectif"},
    "lbl_area": {"en": "Area", "fr": "Zone"},
    "pencil": {"en": "Pencil", "fr": "Crayon à papier"},
    "wait_wet": {"en": "Go on while the paint is still wet.", "fr": "Enchaînez tant que la peinture est mouillée."},
    "wait_touch_dry": {"en": "Before the next step: dry to the touch (about 10 to 20 minutes for a thin layer).",
                       "fr": "Avant l'étape suivante : sec au toucher (environ 10 à 20 minutes en couche fine)."},
    "wait_fully_dry": {"en": "Before the next step: fully dry (an hour or more if the layer is thick).",
                       "fr": "Avant l'étape suivante : bien sec (une heure ou plus si la couche est épaisse)."},
    "lbl_brush": {"en": "Brush", "fr": "Pinceau"},
    "lbl_technique": {"en": "Technique", "fr": "Technique"},
    "lbl_drying": {"en": "Drying", "fr": "Séchage"},
    "lbl_expected": {"en": "Aim for", "fr": "À obtenir"},
    "lbl_avoid": {"en": "Avoid", "fr": "À éviter"},
    "lbl_done": {"en": "Done", "fr": "Terminée"},
    "lbl_lighter": {"en": "Lighter", "fr": "Plus clair"},
    "lbl_darker": {"en": "Darker", "fr": "Plus foncé"},
    "lbl_temp": {"en": "Warmer / cooler", "fr": "Plus chaud / plus froid"},
    "lbl_dull": {"en": "Less vivid", "fr": "Moins vif"},
    "conf_high": {"en": "Close match", "fr": "Très proche"},
    "conf_medium": {"en": "Close, adjust by eye", "fr": "Proche, à ajuster"},
    "conf_low": {"en": "Hard to match", "fr": "Difficile à reproduire"},
    "pdf_no_image": {"en": "Illustration unavailable", "fr": "Illustration indisponible"},
    "pdf_preview_note": {"en": "These illustrations are simplified previews (the reconstruction model was not used).",
                         "fr": "Ces illustrations sont des aperçus simplifiés (le modèle de reconstitution n'a pas été utilisé)."},
    "pdf_page": {"en": "Page {n}", "fr": "Page {n}"},
    "pdf_model_credit": {  # the reference its authors ask for
        "en": "Pictures made with Inverse Painting: Bowei Chen, Yifan Wang, Brian Curless, Ira Kemelmacher-Shlizerman and Steven M. Seitz, "
              "\"Inverse Painting: Reconstructing The Painting Process\", SIGGRAPH Asia 2024 Conference Papers, 2024.",
        "fr": "Images réalisées avec Inverse Painting : Bowei Chen, Yifan Wang, Brian Curless, Ira Kemelmacher-Shlizerman et Steven M. Seitz, "
              "« Inverse Painting: Reconstructing The Painting Process », SIGGRAPH Asia 2024 Conference Papers, 2024."},
    "disclaimer": {"en": "The intermediate images show a plausible way to build up this painting. "
                         "They are a reconstruction, not the original artist's actual process.",
                   "fr": "Les images intermédiaires montrent une façon plausible de construire cette peinture. "
                         "C'est une reconstruction, pas le processus réel de l'artiste."},
}


def of(name: str, lang: str) -> str:
    """French partitive with elision ("de Jaune primaire", "d'Ocre jaune"); English is unchanged."""
    if lang != "fr":
        return name
    return f"d'{name}" if name[:1].lower() in "aeiouyhéèêâîôû" else f"de {name}"


def tr(key: str, lang: str = "en", **kwargs) -> str:
    entry = _T[key]
    text = entry.get(lang) or entry["en"]
    return text.format(**kwargs) if kwargs else text


# Labels written by the reconstruction model (English words), with the French name and the form
# used inside a sentence. Unknown labels are shown as written.
_LABELS: dict[str, tuple[str, str, str, str]] = {
    # key: (EN title, EN in a sentence, FR title, FR in a sentence)
    "sky": ("Sky", "the sky", "Ciel", "le ciel"),
    "cloud": ("Clouds", "the clouds", "Nuages", "les nuages"),
    "tree": ("Trees", "the trees", "Arbres", "les arbres"),
    "forest": ("Forest", "the forest", "Forêt", "la forêt"),
    "water": ("Water", "the water", "Eau", "l'eau"),
    "sea": ("Sea", "the sea", "Mer", "la mer"),
    "ocean": ("Ocean", "the ocean", "Océan", "l'océan"),
    "wave": ("Waves", "the waves", "Vagues", "les vagues"),
    "lake": ("Lake", "the lake", "Lac", "le lac"),
    "river": ("River", "the river", "Rivière", "la rivière"),
    "reflection": ("Reflections", "the reflections", "Reflets", "les reflets"),
    "grass": ("Grass", "the grass", "Herbe", "l'herbe"),
    "field": ("Field", "the field", "Champ", "le champ"),
    "mountain": ("Mountains", "the mountains", "Montagnes", "les montagnes"),
    "hill": ("Hills", "the hills", "Collines", "les collines"),
    "rock": ("Rocks", "the rocks", "Rochers", "les rochers"),
    "sand": ("Sand", "the sand", "Sable", "le sable"),
    "beach": ("Beach", "the beach", "Plage", "la plage"),
    "snow": ("Snow", "the snow", "Neige", "la neige"),
    "ground": ("Ground", "the ground", "Sol", "le sol"),
    "flower": ("Flowers", "the flowers", "Fleurs", "les fleurs"),
    "petal": ("Petals", "the petals", "Pétales", "les pétales"),
    "leaf": ("Leaves", "the leaves", "Feuilles", "les feuilles"),
    "leaves": ("Leaves", "the leaves", "Feuilles", "les feuilles"),
    "foliage": ("Foliage", "the foliage", "Feuillage", "le feuillage"),
    "bush": ("Bushes", "the bushes", "Buissons", "les buissons"),
    "branch": ("Branches", "the branches", "Branches", "les branches"),
    "trunk": ("Trunks", "the trunks", "Troncs", "les troncs"),
    "house": ("House", "the house", "Maison", "la maison"),
    "building": ("Buildings", "the buildings", "Bâtiments", "les bâtiments"),
    "road": ("Road", "the road", "Route", "la route"),
    "path": ("Path", "the path", "Chemin", "le chemin"),
    "bridge": ("Bridge", "the bridge", "Pont", "le pont"),
    "boat": ("Boat", "the boat", "Bateau", "le bateau"),
    "sun": ("Sun", "the sun", "Soleil", "le soleil"),
    "moon": ("Moon", "the moon", "Lune", "la lune"),
    "light": ("Light", "the light", "Lumière", "la lumière"),
    "shadow": ("Shadows", "the shadows", "Ombres", "les ombres"),
    "mist": ("Mist", "the mist", "Brume", "la brume"),
    "fog": ("Fog", "the fog", "Brouillard", "le brouillard"),
    "background": ("Background", "the background", "Arrière-plan", "l'arrière-plan"),
    "foreground": ("Foreground", "the foreground", "Premier plan", "le premier plan"),
    "horizon": ("Horizon", "the horizon", "Horizon", "l'horizon"),
    "detail": ("Details", "the details", "Détails", "les détails"),
    "vase": ("Vase", "the vase", "Vase", "le vase"),
    "table": ("Table", "the table", "Table", "la table"),
    "bird": ("Birds", "the birds", "Oiseaux", "les oiseaux"),
    "star": ("Stars", "the stars", "Étoiles", "les étoiles"),
}


def label_key(word: str) -> str:
    """'Trees' -> 'tree', 'Reflections' -> 'reflection' (crude singular for lookup)."""
    w = word.strip().lower()
    if w in _LABELS:
        return w
    for cut in ("es", "s"):
        if w.endswith(cut) and w[: -len(cut)] in _LABELS:
            return w[: -len(cut)]
    return w


def model_label(raw: str, lang: str = "en") -> tuple[str, str]:
    """(title form, in-sentence form) of a model label such as 'Water, Grass'."""
    parts = list(dict.fromkeys(label_key(p) for p in raw.split(",") if p.strip()))
    titles, phrases = [], []
    for key in parts:
        if key in _LABELS:
            en_t, en_p, fr_t, fr_p = _LABELS[key]
            titles.append(fr_t if lang == "fr" else en_t)
            phrases.append(fr_p if lang == "fr" else en_p)
        else:
            titles.append(key.capitalize())
            phrases.append(f"« {key} »" if lang == "fr" else f"the {key}")
    joiner = " et " if lang == "fr" else " and "
    titles = titles[:1] + [t.lower() for t in titles[1:]]
    title = joiner.join(titles)
    phrase = ", ".join(phrases[:-1]) + joiner + phrases[-1] if len(phrases) > 1 else (phrases[0] if phrases else "")
    return title, phrase
