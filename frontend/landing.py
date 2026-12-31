"""Public page shown to visitors who are not signed in: the collections, a tutorial played step by step, the plans.

It speaks to adults who have never painted and want a pretty picture on their wall. The paintings come from
frontend/static/collections/, written by scripts/make_collections.py.

The tutorial played on the page is a real one, exported by scripts/make_showcase.py to
frontend/static/showcase/.
"""

from __future__ import annotations

import html
import json
from collections.abc import Callable
from pathlib import Path

import streamlit as st

SHOWCASE = Path(__file__).with_name("static") / "showcase"
COLLECTIONS = Path(__file__).with_name("static") / "collections"
# The top of the page: old masters only, the largest first. Details of public-domain paintings of the Met, all with a tutorial.
HERO = (("hero-436535.jpg", {"fr": "Champ de blé avec cyprès, Vincent van Gogh (détail)", "en": "Wheat Field with Cypresses, Vincent van Gogh (detail)"}),
        ("hero-436833.jpg", {"fr": "Coucher de soleil rouge, Arkhyp Kuindzhi (détail)", "en": "Red Sunset, Arkhyp Kuindzhi (detail)"}),
        ("hero-435750.jpg", {"fr": "Beaulieu, la baie des Fourmis, Eugène Boudin (détail)", "en": "Beaulieu: The Bay of Fourmis, Eugène Boudin (detail)"}))
PLAYER = Path(__file__).with_name("showcase.js")

# One colour mix really given by the colour engine for the default five tubes (#E8935F).
EXAMPLE_MIX = ("#E8935F", [("titanium_white", "#FAFAF7", {"fr": "une noisette", "en": "a hazelnut"}),
                           ("primary_yellow", "#F4D21F", {"fr": "un petit pois", "en": "a pea"}),
                           ("primary_red", "#D7262B", {"fr": "une lentille", "en": "a lentil"})])

CSS = """
<style>
  .st-key-landing_hero { margin-top: 14.5rem; flex: none; position: relative; z-index: 1; }
  .st-key-landing_hero button { min-height: 3.2rem; padding: 0 1.7rem; font-size: 1.05rem; }
  .l-section { margin: 5.5rem 0 1.6rem; }
  .l-section h2 { font: 800 clamp(1.9rem, 3.6cqw, 3.1rem)/1.05 'Bricolage Grotesque', sans-serif !important; letter-spacing: -.03em;
    color: #17193A; margin: 0; padding: 0; max-width: 18em; text-wrap: balance; }
  .l-section p { font-size: 1.12rem; line-height: 1.55; max-width: 38rem; color: #17193A; margin: .9rem 0 0; }

  /* The canvases: hung beside the title, then by collection. */
  .l-canvas { display: block; width: 100%; aspect-ratio: 3 / 4; object-fit: cover; border-radius: 3px;
    box-shadow: 0 0 0 1px rgba(23,25,58,.06), 4px 4px 0 #E6DBC6, 0 26px 34px -18px rgba(16,25,79,.55); }
  .l-wall { display: grid; grid-template-columns: 1.55fr 1fr; gap: 1.3rem; max-width: 30rem; margin-left: auto; align-items: center; }
  .l-wall img:first-child { grid-row: 1 / 3; }
  .l-sets { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2.6rem clamp(1.4rem, 3cqw, 2.6rem); }
  .l-set h3 { font: 800 1.35rem/1.15 'Bricolage Grotesque', sans-serif !important; letter-spacing: -.02em; color: #17193A; margin: 1.3rem 0 0; padding: 0; }
  .l-set p { margin: .35rem 0 0; font-size: 1rem; line-height: 1.45; color: #55566F; }
  .l-set .count { display: inline-block; margin-top: .7rem; background: #F6E3B4; color: #17193A; border-radius: 999px; padding: .2rem .8rem; font-weight: 600; font-size: .85rem; }
  /* Three canvases of the collection, the middle one in front. */
  .l-trio { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: center; padding: 0 4%; }
  .l-trio img { width: 118%; margin-left: -9%; transform: rotate(-4deg) scale(.88); }
  .l-trio img:nth-child(2) { position: relative; z-index: 1; transform: none; }
  .l-trio img:nth-child(3) { transform: rotate(4deg) scale(.88); }
  .st-key-landing_all { margin-top: 2.6rem; }
  .l-for { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.4rem clamp(1.4rem, 3cqw, 3rem); }
  .l-for h3 { font: 700 1.3rem/1.2 'Bricolage Grotesque', sans-serif !important; margin: 0; padding: 0; color: #2236B0; }
  .l-for p { font-size: 1.05rem; line-height: 1.55; margin: .6rem 0 0; color: #17193A; }

  /* The tutorial, played step by step. */
  .l-demo { max-width: 58rem; display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 1.8rem clamp(1.6rem, 4cqw, 4rem); align-items: start; }
  .l-demo.off { display: none; }
  .l-choose { display: flex; flex-wrap: wrap; gap: .7rem; margin: 0 0 1.6rem; }
  .l-choose button { border: 1.5px solid #2236B0; background: #FFFFFF; color: #2236B0; border-radius: 999px; padding: .6rem 1.3rem; font: 600 1rem 'Instrument Sans', sans-serif; cursor: pointer; }
  .l-choose button.on { background: #2236B0; color: #FFFFFF; }
  .l-choose button:focus-visible { outline: 3px solid #F5B31B; outline-offset: 3px; }
  .l-stage { width: calc(min(42vh, 21rem) * var(--ratio)); max-width: 100%; justify-self: center; position: relative; aspect-ratio: var(--ratio); border-radius: 3px; background: #FFFDF8;
    box-shadow: 0 0 0 1px rgba(23,25,58,.06), 6px 6px 0 #E6DBC6, 0 44px 60px -30px rgba(16,25,79,.65); }
  .l-stage img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; border-radius: 3px; opacity: 0; transition: opacity .9s ease; }
  .l-stage img.on { opacity: 1; }
  .l-panel { display: grid; }
  .l-step { grid-area: 1 / 1; visibility: hidden; opacity: 0; transform: translateY(10px); transition: opacity .45s ease, transform .45s ease, visibility 0s .45s; }
  .l-step.on { visibility: visible; opacity: 1; transform: none; transition: opacity .45s ease .15s, transform .45s ease .15s; }
  .l-step .count { font-weight: 700; color: #2236B0; margin: 0; font-size: 1.05rem; }
  .l-step h3 { font: 800 clamp(1.5rem, 2.7cqw, 2.3rem)/1.1 'Bricolage Grotesque', sans-serif !important; letter-spacing: -.025em; color: #17193A;
    margin: .5rem 0 0; padding: 0; text-wrap: balance; }
  .l-step p.do { font-size: 1.08rem; line-height: 1.55; color: #17193A; margin: .9rem 0 1.1rem; }
  .l-step .swatch { margin-top: .5rem; }
  .l-blend { display: flex; flex-wrap: wrap; align-items: center; margin-top: 1rem; }
  .l-blend b { flex-basis: 100%; font-size: 1rem; color: #17193A; }
  .l-strip { grid-column: 1 / -1; display: flex; gap: 10px; overflow-x: auto; padding: 6px 4px 10px; }
  .l-strip button { flex: 1 0 60px; min-width: 60px; padding: 0; border: 0; background: none; cursor: pointer; color: #55566F; font: 600 .92rem 'Instrument Sans', sans-serif; }
  .l-strip img { width: 100%; aspect-ratio: 1.25; object-fit: cover; border-radius: 8px; display: block; opacity: .62; transition: opacity .3s, box-shadow .3s; }
  .l-strip span { display: block; margin-top: .4rem; }
  .l-strip button:hover img, .l-strip button.past img, .l-strip button.on img { opacity: 1; }
  .l-strip button.on { color: #2236B0; }
  .l-strip button.on img { box-shadow: 0 0 0 3px #FCF8F0, 0 0 0 6px #2236B0; }
  .l-strip button:focus-visible, .l-play:focus-visible { outline: 3px solid #F5B31B; outline-offset: 3px; border-radius: 8px; }
  .l-credit { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: .5rem 1.4rem; align-items: center; color: #55566F; font-size: .95rem; }
  .l-play { border: 1.5px solid #2236B0; color: #2236B0; background: #FFFFFF; border-radius: 999px; padding: .5rem 1.15rem; font: 600 .95rem 'Instrument Sans', sans-serif; cursor: pointer; }

  .l-mix { display: grid; grid-template-columns: 1.1fr 1fr; gap: clamp(1.4rem, 4cqw, 4rem); align-items: center; background: #FFFFFF;
    border-radius: 30px; padding: clamp(1.4rem, 4cqw, 3.4rem); margin-top: 5.5rem; box-shadow: 0 2px 0 #E9DFCC, 0 30px 60px -28px rgba(16,25,79,.38); }
  .l-mix h2 { font: 800 clamp(1.7rem, 3cqw, 2.6rem)/1.08 'Bricolage Grotesque', sans-serif !important; letter-spacing: -.03em; margin: 0; padding: 0; color: #17193A; }
  .l-mix p { font-size: 1.08rem; line-height: 1.6; margin: 1rem 0 0; color: #17193A; }
  .l-recipe { display: flex; flex-direction: column; gap: .4rem; }
  .l-recipe .dab { margin-right: 4px; }

  [class*="st-key-plan_"] { background: #FFFFFF; border-radius: 26px; padding: 1.8rem 1.7rem; box-shadow: 0 2px 0 #E9DFCC, 0 24px 44px -28px rgba(16,25,79,.45); }
  .l-plan h3 { font: 700 1.4rem 'Bricolage Grotesque', sans-serif !important; margin: 0; padding: 0; color: #17193A; }
  .l-plan .price { font: 800 2.7rem/1 'Bricolage Grotesque', sans-serif; letter-spacing: -.03em; margin: 1rem 0 .2rem; color: #17193A; }
  .l-plan .price small { font: 400 1rem 'Instrument Sans', sans-serif; letter-spacing: 0; color: #55566F; }
  .l-plan ul { list-style: none; margin: 1.2rem 0 .4rem; padding: 0; }
  .l-plan li { margin: 0 0 .6rem; padding-left: 1.6rem; position: relative; font-size: 1rem; color: #17193A; }
  .l-plan li::before { content: ""; position: absolute; left: 0; top: .38em; width: .85em; height: .78em; background: var(--c);
    border-radius: 58% 42% 53% 47% / 52% 60% 40% 48%; }
  .l-reviews { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 17rem), 1fr)); gap: 1.4rem; }
  .l-reviews figure { margin: 0; background: #FFFFFF; border-radius: 24px; padding: 1.5rem 1.6rem; display: flex; flex-direction: column; gap: .8rem; max-width: 30rem;
    box-shadow: 0 1px 0 #E9DFCC, 0 16px 34px -24px rgba(16,25,79,.45); }
  .l-reviews img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 14px; }
  .l-reviews .face { font-size: 2rem; line-height: 1; }
  .l-reviews blockquote { margin: 0; padding: 0; border: 0; color: #17193A; font-size: 1.05rem; line-height: 1.5; overflow-wrap: anywhere; white-space: pre-line; }
  .l-reviews figcaption { margin-top: auto; color: #55566F; }
  .l-reviews figcaption b { display: block; color: #17193A; }
  .l-foot { margin-top: 4.5rem; color: #55566F; font-size: .95rem; max-width: 46rem; }
  @media (max-width: 720px) {
    .st-key-landing_hero { margin-top: 13.5rem; }
    .l-wall { margin: 1.5rem auto 0; max-width: 22rem; }
    .l-sets { grid-template-columns: minmax(0, 1fr); }
    .l-trio { padding: 0 12%; }
    .l-for { grid-template-columns: minmax(0, 1fr); }
    .l-demo { grid-template-columns: minmax(0, 1fr); }
    .l-strip { grid-row: 2; }
    .l-strip button { flex: 0 0 74px; }
    .l-mix { grid-template-columns: 1fr; }
  }
</style>
"""


EXAMPLES = ("easy", "master")  # in the order of the page


def demos() -> dict[str, dict]:
    """The tutorials played on the page: a drawn painting and an old master."""
    return {k: json.loads(path.read_text("utf-8")) for k in EXAMPLES if (path := SHOWCASE / k / "demo.json").exists()}


def demo_html(d: dict, example: str, shown: bool, t: Callable[..., str], lang: str, swatch: Callable[..., str], pigment: Callable[[str], str], brush: Callable[[str], str]) -> str:
    def say(texts: dict) -> str:
        return html.escape(texts.get(lang) or next(iter(texts.values())))

    n, colon = len(d["steps"]), t("colon")
    pictures = [(d["original"], t("land_original"))] + [(s["image"], s["title"].get(lang) or next(iter(s["title"].values()))) for s in d["steps"]]
    stage = "".join(f'<img src="app/static/showcase/{example}/{f}" alt="{html.escape(a)}"{" class=on" if i == 0 else ""}>' for i, (f, a) in enumerate(pictures))
    panels = [f'<div class="l-step on"><p class="count">{html.escape(t("land_original"))}</p><h3>{say(d["title"])}</h3><p class="do">{html.escape(t("land_original_text", n=n))}</p></div>']
    for i, s in enumerate(d["steps"], 1):
        blends = "".join(f'<div class="l-blend"><b>{say(m["name"]).capitalize()}</b>'
                         + "".join(swatch(h, f"{pigment(p)}{colon}{q[lang]}") for p, h, q in m["parts"]) + "</div>" for m in s["mixes"][:1])
        panels.append(f'<div class="l-step"><p class="count">{html.escape(t("step_of", i=i, n=n))}</p><h3>{say(s["title"])}</h3>'
                      f'<p class="do">{say(s["text"])}</p><span class="pill olive">{html.escape(brush(s["brush"]))}</span>{blends}</div>')
    strip = "".join(f'<button type="button"><img src="app/static/showcase/{example}/{f}" alt="" loading="lazy"><span>{html.escape(t("land_original_short") if i == 0 else str(i))}</span></button>'
                    for i, (f, _) in enumerate(pictures))
    return (f'<div class="l-demo{"" if shown else " off"}" style="--ratio:{d["ratio"]}"><div class="l-stage">{stage}</div><div class="l-panel">{"".join(panels)}</div>'
            f'<div class="l-strip">{strip}</div><div class="l-credit"><button type="button" class="l-play" data-play="{html.escape(t("land_play"))}" '
            f'data-stop="{html.escape(t("land_stop"))}">{html.escape(t("land_play"))}</button><span>{", ".join(x for x in (say(d["title"]), html.escape(d["credit"])) if x)}. {html.escape(t(f"land_real_{example}"))}</span></div></div>')


def demos_html(found: dict[str, dict], *how) -> str:
    """The examples, one shown at a time, with a button for each when there are several."""
    t = how[0]
    choice = "".join(f'<button type="button" class="{"on" if i == 0 else ""}" aria-pressed="{"true" if i == 0 else "false"}">{html.escape(t(f"land_example_{k}"))}</button>' for i, k in enumerate(found))
    return (f'<div class="l-choose">{choice}</div>' if len(found) > 1 else "") + "".join(demo_html(d, k, i == 0, *how) for i, (k, d) in enumerate(found.items()))


# On a painting whose tutorial does not exist yet: a padlock and the word, over the picture in full colour.
# The padlock is a mask in the style sheet: Streamlit removes drawings (svg) from the page itself.
PADLOCK = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.6'%3E"
           "%3Crect x='4.5' y='10.5' width='15' height='10' rx='2' fill='black'/%3E%3Cpath d='M8 10V7.5a4 4 0 0 1 8 0V10'/%3E%3C/svg%3E")
LOCK_CSS = ("<style>.locked { position: relative; display: block; } .locked > .lock { position: absolute; left: .7rem; top: .7rem; display: inline-flex; align-items: center; gap: .35rem;"
            " background: #17193A; color: #FDF8EE; border-radius: 99px; padding: .38rem .75rem .38rem .6rem; font-size: .85rem; font-weight: 600; line-height: 1; }"
            f' .locked > .lock::before {{ content: ""; width: 1.05rem; height: 1.05rem; background: currentColor; -webkit-mask: url("{PADLOCK}") center / contain no-repeat; mask: url("{PADLOCK}") center / contain no-repeat; }}</style>')


def locked(picture: str, t: Callable[..., str]) -> str:
    return f'<span class="locked">{picture}<span class="lock">{html.escape(t("coming"))}</span></span>'


def collections() -> dict[str, list[dict]]:
    return json.loads((COLLECTIONS / "cards.json").read_text("utf-8"))


def collection_html(name: str, cards: list[dict], count: int, t: Callable[..., str], lang: str) -> str:
    """A taste of a collection: three of its canvases and how many there are. The rest is seen after signing in."""
    canvases = "".join(f'<img class="l-canvas" src="app/static/collections/{c["image"]}" alt="{html.escape(c["title"][lang])}" loading="lazy">' for c in cards[:3])
    number = t("land_count", n=count) if count else t("coming")
    return (f'<article class="l-set"><div class="l-trio">{canvases}</div><h3>{html.escape(t(f"collection_{name}"))}</h3>'
            f'<p>{html.escape(t(f"collection_{name}_lead"))}</p><span class="count">{html.escape(number)}</span></article>')


FACES = {1: "\U0001F61E", 2: "\U0001F641", 3: "\U0001F610", 4: "\U0001F642", 5: "\U0001F600"}


def reviews_html(reviews: list[dict], t: Callable[..., str]) -> str:
    """What the first painters said. Nothing at all until there is a real one."""
    if not reviews:
        return ""

    def photo(r: dict) -> str:  # "picture": a data address, added by the page
        return f'<img src="{r["picture"]}" alt="{html.escape(t("works_alt", title=r["course_title"]))}">' if r.get("picture") else ""

    cards = "".join(
        f'<figure>{photo(r)}<span class="face" role="img" aria-label="{html.escape(t(f"review_{r["rating"]}"))}">{FACES[r["rating"]]}</span>'
        f'<blockquote lang="{html.escape(r["lang"])}">{html.escape(r["text"])}</blockquote>'
        f'<figcaption><b>{html.escape(r["first_name"] or t("land_reviews_someone"))}</b>{html.escape(r["course_title"])}</figcaption></figure>' for r in reviews)
    return (f'<section class="l-section"><h2>{html.escape(t("land_reviews_title"))}</h2><p>{html.escape(t("land_reviews_text"))}</p></section>'
            f'<div class="l-reviews">{cards}</div>')


def plan_card(plan: dict, t: Callable[..., str], colour: str) -> str:
    price = t("plan_free") if plan["price_eur_month"] == 0 else f'{plan["price_eur_month"]} €<small>&nbsp;{t("plan_per_month")}</small>'
    points = [t("plan_gallery_all" if plan["full_gallery"] else "plan_gallery_free"), t("plan_mixes"), t("plan_pdf")]
    return (f'<div class="l-plan" style="--c:{colour}"><h3>{html.escape(t("plan_name_" + plan["id"]))}</h3><div class="price">{price}</div>'
            f'<ul>{"".join(f"<li>{html.escape(p)}</li>" for p in points)}</ul></div>')


PLAN_COLOURS = ("#0B7A5E", "#2236B0", "#E5391E")


def render(t: Callable[..., str], plans: list[dict], drips: Callable[..., None], swatch: Callable[..., str],
           pigment: Callable[[str], str], brush: Callable[[str], str], lang: str, sign_in: Callable[[], None],
           counts: dict[str, int], masters: Callable[[], None], reviews: list[dict]) -> None:
    """`reviews`: chosen by the administrator. `counts`: tutorials of each collection in the gallery. `masters`: the section of the old masters, first on the page."""
    sets = collections()
    st.html(CSS)
    drips(short=True)
    with st.container(key="landing_hero"):
        words, wall = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with words:
        st.html(f'<h1 class="hero-title">{html.escape(t("land_title"))}</h1><p class="lead">{html.escape(t("land_lead"))}</p>')
        if st.button(t("sign_in"), type="primary", icon=":material/login:", key="sign_in_top"):
            sign_in()
    wall.html('<div class="l-wall">' + "".join(f'<img class="l-canvas" src="app/static/{f}" alt="{html.escape(alt[lang])}">' for f, alt in HERO) + "</div>")

    masters()

    st.html(f'<section class="l-section"><h2>{html.escape(t("land_collections_title"))}</h2><p>{html.escape(t("land_collections_text"))}</p></section>')
    st.html('<div class="l-sets">' + "".join(collection_html(name, cards, counts.get(name, 0), t, lang) for name, cards in sets.items()) + "</div>")
    if total := sum(counts.values()):
        with st.container(key="landing_all", horizontal_alignment="center"):
            if st.button(t("land_see_all", n=total), type="primary", icon=":material/login:", key="sign_in_collections"):
                sign_in()

    reasons = "".join(f'<div><h3>{html.escape(t(f"land_for_{k}"))}</h3><p>{html.escape(t(f"land_for_{k}_text"))}</p></div>' for k in ("draw", "kit", "fail"))
    st.html(f'<section class="l-section"><h2>{html.escape(t("land_for_title"))}</h2></section><div class="l-for">{reasons}</div>')

    if examples := demos():
        st.html(f'<section class="l-section"><h2>{html.escape(t("land_result_title"))}</h2><p>{html.escape(t("land_result_text"))}</p></section>')
        st.html(demos_html(examples, t, lang, swatch, pigment, brush) + f"<script>{PLAYER.read_text('utf-8')}</script>", unsafe_allow_javascript=True)

    target, parts = EXAMPLE_MIX
    recipe = "".join(swatch(hex_, f"{pigment(pid)}{t('colon')}{amount[lang]}") for pid, hex_, amount in parts)
    st.html(f'<section class="l-mix"><div><h2>{html.escape(t("land_mix_title"))}</h2><p>{html.escape(t("land_mix_text"))}</p></div>'
            f'<div class="l-recipe">{swatch(target, t("land_mix_name"), big=True)}<br>{recipe}</div></section>')

    if reviews:
        st.html(reviews_html(reviews, t))

    st.html(f'<section class="l-section"><h2>{html.escape(t("land_plans_title"))}</h2><p>{html.escape(t("land_plans_text"))}</p></section>')
    if len(plans) == 1:  # nothing to compare while everything is free
        if st.button(t("plan_start"), key="sign_in_bottom", type="primary", icon=":material/login:"):
            sign_in()
    else:
        for col, plan, colour in zip(st.columns(len(plans), gap="medium"), plans, PLAN_COLOURS):
            with col, st.container(key=f"plan_{plan['id']}"):
                st.html(plan_card(plan, t, colour))
                if st.button(t("plan_start"), key=f"choose_{plan['id']}", type="primary", width="stretch"):
                    sign_in()
    st.html(f'<p class="l-foot">{html.escape(t("land_note"))}</p>')
