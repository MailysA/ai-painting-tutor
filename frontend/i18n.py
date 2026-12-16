"""UI strings in English and French. Use t("key", **format_args)."""

from __future__ import annotations

LANGS = {"fr": "Français", "en": "English"}

STRINGS: dict[str, dict[str, str]] = {
    # sidebar
    "language": {"en": "Language", "fr": "Langue"},
    "my_courses": {"en": "My courses", "fr": "Mes cours"},
    "no_courses": {"en": "Your saved courses will appear here.", "fr": "Vos cours enregistrés apparaîtront ici."},
    "new_painting": {"en": "New painting", "fr": "Nouvelle peinture"},
    "course": {"en": "Course", "fr": "Cours"},
    # errors
    "backend_down": {"en": "The painting tutor service is not reachable. Is the backend running?",
                     "fr": "Le service du professeur de peinture est injoignable. Le backend est-il lancé ?"},
    "error": {"en": "Something went wrong: {detail}", "fr": "Un problème est survenu : {detail}"},
    # home
    "eyebrow_home": {"en": "Your acrylic painting teacher", "fr": "Votre professeur de peinture acrylique"},
    "home_title": {"en": "Learn to paint the artwork you love", "fr": "Apprenez à peindre l'œuvre que vous aimez"},
    "home_lead": {"en": "Upload a painting you would like to reproduce. We will study it with you, work out the colour "
                        "mixes from your own paints, and guide you step by step on your real canvas.",
                  "fr": "Importez une peinture que vous aimeriez reproduire. Nous l'étudierons ensemble, calculerons les "
                        "mélanges de couleurs avec vos propres peintures, et vous guiderons étape par étape sur votre vraie toile."},
    "upload_title": {"en": "Upload your painting", "fr": "Importez votre peinture"},
    "upload_label": {"en": "Choose a photo or image of the painting (PNG, JPG or WebP)",
                     "fr": "Choisissez une photo ou une image de la peinture (PNG, JPG ou WebP)"},
    "upload_help": {"en": "Drag and drop the file here, or click Browse files.",
                    "fr": "Glissez-déposez le fichier ici, ou cliquez sur « Browse files »."},
    "uploading": {"en": "Uploading…", "fr": "Envoi en cours…"},
    "alt_uploaded": {"en": "Your uploaded reference painting", "fr": "Votre peinture de référence importée"},
    "continue_materials": {"en": "Continue: choose my materials", "fr": "Continuer : choisir mon matériel"},
    # materials
    "eyebrow_materials": {"en": "Step 1 of 3 · Your materials", "fr": "Étape 1 sur 3 · Votre matériel"},
    "materials_title": {"en": "What do you paint with?", "fr": "Avec quoi peignez-vous ?"},
    "materials_caption": {"en": "Everything is already filled in with a classic beginner setup. Adjust only if you want to.",
                          "fr": "Tout est déjà rempli avec un équipement de débutant classique. Modifiez seulement si vous le souhaitez."},
    "your_level": {"en": "Your level", "fr": "Votre niveau"},
    "beginner": {"en": "Beginner", "fr": "Débutant"},
    "intermediate": {"en": "Intermediate", "fr": "Intermédiaire"},
    "your_paints": {"en": "Your acrylic paints", "fr": "Vos peintures acryliques"},
    "basic_palette": {"en": "Basic palette", "fr": "Palette de base"},
    "extra_tubes": {"en": "Extra tubes you may have", "fr": "Tubes supplémentaires que vous avez peut-être"},
    "selected": {"en": "Selected:", "fr": "Sélection :"},
    "your_brushes": {"en": "Your brushes", "fr": "Vos pinceaux"},
    "your_canvas": {"en": "Your canvas", "fr": "Votre toile"},
    "canvas_size": {"en": "Canvas size", "fr": "Format de la toile"},
    "custom": {"en": "Custom", "fr": "Personnalisé"},
    "width_cm": {"en": "Width (cm)", "fr": "Largeur (cm)"},
    "height_cm": {"en": "Height (cm)", "fr": "Hauteur (cm)"},
    "need_paint_brush": {"en": "Choose at least one paint and one brush.", "fr": "Choisissez au moins une peinture et un pinceau."},
    "back": {"en": "Back", "fr": "Retour"},
    "study_painting": {"en": "Study my painting", "fr": "Étudier ma peinture"},
    # analysis
    "eyebrow_analysis": {"en": "Step 2 of 3 · Looking closely", "fr": "Étape 2 sur 3 · Observer attentivement"},
    "analysis_title": {"en": "Let's study your painting", "fr": "Étudions votre peinture"},
    "studying": {"en": "Studying the painting… this can take a minute.", "fr": "Étude de la peinture… cela peut prendre une minute."},
    "alt_studied": {"en": "The reference painting being studied", "fr": "La peinture de référence étudiée"},
    "main_colours": {"en": "Main colours", "fr": "Couleurs principales"},
    "easy": {"en": "Gentle", "fr": "Accessible"},
    "medium": {"en": "Moderate", "fr": "Intermédiaire"},
    "hard": {"en": "Challenging", "fr": "Exigeant"},
    "composition": {"en": "Composition", "fr": "Composition"},
    "background": {"en": "Background", "fr": "Arrière-plan"},
    "middle_ground": {"en": "Middle ground", "fr": "Plan intermédiaire"},
    "foreground": {"en": "Foreground", "fr": "Premier plan"},
    "light": {"en": "Light", "fr": "Lumière"},
    "shadows": {"en": "Shadows", "fr": "Ombres"},
    "harmony": {"en": "Colour harmony", "fr": "Harmonie des couleurs"},
    "suggested_order": {"en": "Suggested order", "fr": "Ordre suggéré"},
    "seen_vs_interpreted": {"en": "What we see vs. what we interpret", "fr": "Ce que l'on voit et ce que l'on interprète"},
    "seen": {"en": "Seen", "fr": "Observé"},
    "interpreted": {"en": "Interpreted", "fr": "Interprété"},
    "back_materials": {"en": "Materials", "fr": "Matériel"},
    "create_course": {"en": "Create my painting course", "fr": "Créer mon cours de peinture"},
    # course
    "preparing": {"en": "Preparing your course…", "fr": "Préparation de votre cours…"},
    "try_again": {"en": "Try again", "fr": "Réessayer"},
    "eyebrow_course": {"en": "Step 3 of 3 · Your painting course", "fr": "Étape 3 sur 3 · Votre cours de peinture"},
    "progress": {"en": "{done} of {n} steps completed", "fr": "{done} étape(s) terminée(s) sur {n}"},
    "this_step": {"en": "This step", "fr": "Cette étape"},
    "original": {"en": "Original painting", "fr": "Peinture originale"},
    "alt_stage": {"en": "How the canvas could look at the end of step {n}", "fr": "À quoi la toile pourrait ressembler à la fin de l'étape {n}"},
    "alt_original": {"en": "The original reference painting", "fr": "La peinture de référence originale"},
    "disclaimer": {"en": "These images show a plausible way to build up this painting. They are a reconstruction, "
                         "not the original artist's actual process.",
                   "fr": "Ces images montrent une façon plausible de construire cette peinture. C'est une reconstruction, "
                         "pas le processus réel de l'artiste."},
    "preview_warning": {"en": "Simplified preview: the reconstruction model is not connected, so these images are only a rough approximation.",
                        "fr": "Aperçu simplifié : le modèle de reconstruction n'est pas connecté, ces images ne sont qu'une approximation grossière."},
    "step_of": {"en": "Step {i} of {n}", "fr": "Étape {i} sur {n}"},
    "goal": {"en": "Goal", "fr": "Objectif"},
    "where": {"en": "Where", "fr": "Zone"},
    "what_to_do": {"en": "What to do", "fr": "Ce qu'il faut faire"},
    "colours_to_mix": {"en": "Colours to mix", "fr": "Couleurs à mélanger"},
    "you_should_see": {"en": "You should now see", "fr": "Vous devriez maintenant voir"},
    "drying": {"en": "Drying", "fr": "Séchage"},
    "mistakes": {"en": "Common mistakes to avoid", "fr": "Erreurs fréquentes à éviter"},
    "finished_step": {"en": "I've finished this step", "fr": "J'ai terminé cette étape"},
    "previous": {"en": "Previous", "fr": "Précédent"},
    "next": {"en": "Next", "fr": "Suivant"},
    "change_paints": {"en": "Change my paints", "fr": "Changer mes peintures"},
    "course_other_language": {
        "en": "This course was written by the AI teacher in another language. Create it again to get it in English.",
        "fr": "Ce cours a été rédigé par le professeur IA dans une autre langue. Recréez-le pour l'obtenir en français."},
    "download_pdf": {"en": "Download the PDF to print", "fr": "Télécharger le PDF à imprimer"},
    "pdf_help": {"en": "Your painting, the colour mixes and one line per step, with a box to tick. Open it, then print.",
                 "fr": "Votre tableau, les mélanges de couleurs et une ligne par étape, avec une case à cocher. Ouvrez-le puis imprimez-le."},
    # regions of the canvas (DominantColor.where)
    "upper part": {"en": "upper part", "fr": "partie haute"},
    "middle": {"en": "middle", "fr": "milieu"},
    "lower part": {"en": "lower part", "fr": "partie basse"},
    "throughout": {"en": "throughout", "fr": "partout"},
    # mixes
    "conf_high": {"en": "Reliable mix", "fr": "Mélange fiable"},
    "conf_medium": {"en": "Approximate mix", "fr": "Mélange approximatif"},
    "conf_low": {"en": "Hard to match", "fr": "Difficile à reproduire"},
    "adjust": {"en": "Adjust “{name}”", "fr": "Ajuster « {name} »"},
    "lighter": {"en": "Lighter", "fr": "Plus clair"},
    "darker": {"en": "Darker", "fr": "Plus foncé"},
    "warmer_cooler": {"en": "Warmer / cooler", "fr": "Plus chaud / plus froid"},
    "less_vivid": {"en": "Less vivid", "fr": "Moins vif"},
}

# Display names only: the app keeps stable English ids for pigments and brushes.
PIGMENT_NAMES_FR = {
    "primary_yellow": "Jaune primaire", "primary_red": "Rouge primaire", "primary_blue": "Bleu primaire",
    "titanium_white": "Blanc de titane", "black": "Noir", "orange": "Orange", "green": "Vert", "violet": "Violet",
    "burnt_sienna": "Terre de Sienne brûlée", "yellow_ochre": "Ocre jaune", "burnt_umber": "Terre d'ombre brûlée",
    "pink": "Rose", "turquoise": "Turquoise", "ultramarine_blue": "Bleu outremer", "emerald_green": "Vert émeraude",
}
BRUSH_NAMES_FR = {
    "flat": "Pinceau plat", "round": "Pinceau rond", "detail": "Pinceau à détails",
    "filbert": "Pinceau langue de chat", "fan": "Pinceau éventail",
}


def t(key: str, lang: str, **kwargs) -> str:
    text = STRINGS[key].get(lang) or STRINGS[key]["en"]
    return text.format(**kwargs) if kwargs else text


def pigment_name(pid: str, default: str, lang: str) -> str:
    return PIGMENT_NAMES_FR.get(pid, default) if lang == "fr" else default


def brush_name(bid: str, default: str, lang: str) -> str:
    return BRUSH_NAMES_FR.get(bid, default) if lang == "fr" else default
