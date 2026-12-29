"""Public page shown to visitors who are not signed in: the product, its result, the plans.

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
PLAYER = Path(__file__).with_name("showcase.js")

# One colour mix really given by the colour engine for the default five tubes (#E8935F).
EXAMPLE_MIX = ("#E8935F", [("titanium_white", "#FAFAF7", 12), ("primary_yellow", "#F4D21F", 3), ("primary_red", "#D7262B", 1)])

CSS = """
<style>
  .st-key-landing_hero { margin-top: 14.5rem; flex: none; position: relative; z-index: 1; }
  .st-key-landing_hero button { min-height: 3.2rem; padding: 0 1.7rem; font-size: 1.05rem; }
  .l-section { margin: 5.5rem 0 1.6rem; }
  .l-section h2 { font: 800 clamp(1.9rem, 3.6cqw, 3.1rem)/1.05 'Bricolage Grotesque', sans-serif !important; letter-spacing: -.03em;
    color: #17193A; margin: 0; padding: 0; max-width: 18em; text-wrap: balance; }
  .l-section p { font-size: 1.12rem; line-height: 1.55; max-width: 38rem; color: #17193A; margin: .9rem 0 0; }

  /* The tutorial, played step by step. */
  .l-demo { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr); gap: 1.8rem clamp(1.6rem, 4cqw, 4rem); align-items: start; }
  .l-stage { position: relative; aspect-ratio: var(--ratio); border-radius: 3px; background: #FFFDF8;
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
  .l-strip button { flex: 1 0 74px; min-width: 74px; padding: 0; border: 0; background: none; cursor: pointer; color: #55566F; font: 600 .92rem 'Instrument Sans', sans-serif; }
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
  .l-foot { margin-top: 4.5rem; color: #55566F; font-size: .95rem; max-width: 46rem; }
  @media (max-width: 720px) {
    .st-key-landing_hero { margin-top: 13.5rem; }
    .l-demo { grid-template-columns: minmax(0, 1fr); }
    .l-strip { grid-row: 2; }
    .l-strip button { flex: 0 0 74px; }
    .l-mix { grid-template-columns: 1fr; }
  }
</style>
"""


def demo() -> dict | None:
    path = SHOWCASE / "demo.json"
    return json.loads(path.read_text("utf-8")) if path.exists() else None


def demo_html(d: dict, t: Callable[..., str], lang: str, swatch: Callable[..., str], pigment: Callable[[str], str], brush: Callable[[str], str]) -> str:
    def say(texts: dict) -> str:
        return html.escape(texts.get(lang) or next(iter(texts.values())))

    n = len(d["steps"])
    pictures = [(d["original"], t("land_original"))] + [(s["image"], s["title"].get(lang) or next(iter(s["title"].values()))) for s in d["steps"]]
    stage = "".join(f'<img src="app/static/showcase/{f}" alt="{html.escape(a)}"{" class=on" if i == 0 else ""}>' for i, (f, a) in enumerate(pictures))
    panels = [f'<div class="l-step on"><p class="count">{html.escape(t("land_original"))}</p><h3>{say(d["title"])}</h3><p class="do">{html.escape(t("land_original_text", n=n))}</p></div>']
    for i, s in enumerate(d["steps"], 1):
        blends = "".join(f'<div class="l-blend"><b>{say(m["name"]).capitalize()}</b>'
                         + "".join(swatch(h, f"{pigment(p)} × {q}") for p, h, q in m["parts"]) + "</div>" for m in s["mixes"][:1])
        panels.append(f'<div class="l-step"><p class="count">{html.escape(t("step_of", i=i, n=n))}</p><h3>{say(s["title"])}</h3>'
                      f'<p class="do">{say(s["text"])}</p><span class="pill olive">{html.escape(brush(s["brush"]))}</span>{blends}</div>')
    strip = "".join(f'<button type="button"><img src="app/static/showcase/{f}" alt="" loading="lazy"><span>{html.escape(t("land_original_short") if i == 0 else str(i))}</span></button>'
                    for i, (f, _) in enumerate(pictures))
    return (f'<div class="l-demo" style="--ratio:{d["ratio"]}"><div class="l-stage">{stage}</div><div class="l-panel">{"".join(panels)}</div>'
            f'<div class="l-strip">{strip}</div><div class="l-credit"><button type="button" class="l-play" data-play="{html.escape(t("land_play"))}" '
            f'data-stop="{html.escape(t("land_stop"))}">{html.escape(t("land_play"))}</button><span>{say(d["title"])}, {html.escape(d["credit"])}. {html.escape(t("land_real"))}</span></div></div>')


def plan_card(plan: dict, t: Callable[..., str], colour: str) -> str:
    price = t("plan_free") if plan["price_eur_month"] == 0 else f'{plan["price_eur_month"]} €<small>&nbsp;{t("plan_per_month")}</small>'
    points = [t("plan_gallery_all" if plan["full_gallery"] else "plan_gallery_free"), t("plan_mixes"), t("plan_pdf")]
    return (f'<div class="l-plan" style="--c:{colour}"><h3>{html.escape(t("plan_name_" + plan["id"]))}</h3><div class="price">{price}</div>'
            f'<ul>{"".join(f"<li>{html.escape(p)}</li>" for p in points)}</ul></div>')


PLAN_COLOURS = ("#0B7A5E", "#2236B0", "#E5391E")


def render(t: Callable[..., str], plans: list[dict], drips: Callable[[], None], swatch: Callable[..., str],
           pigment: Callable[[str], str], brush: Callable[[str], str], lang: str, sign_in: Callable[[], None],
           gallery: Callable[[], None]) -> None:
    st.html(CSS)
    drips()
    with st.container(key="landing_hero"):
        st.html(f'<h1 class="hero-title">{html.escape(t("land_title"))}</h1><p class="lead">{html.escape(t("land_lead"))}</p>')
        if st.button(t("sign_in"), type="primary", icon=":material/login:", key="sign_in_top"):
            sign_in()

    gallery()
    if tutorial := demo():
        st.html(f'<section class="l-section"><h2>{html.escape(t("land_result_title", n=len(tutorial["steps"])))}</h2><p>{html.escape(t("land_result_text"))}</p></section>')
        st.html(demo_html(tutorial, t, lang, swatch, pigment, brush) + f"<script>{PLAYER.read_text('utf-8')}</script>", unsafe_allow_javascript=True)

    st.html(f'<section class="l-section"><h2>{html.escape(t("land_focus_title"))}</h2><p>{html.escape(t("land_focus_text"))}</p></section>')

    target, parts = EXAMPLE_MIX
    recipe = "".join(swatch(hex_, f"{pigment(pid)} × {n}") for pid, hex_, n in parts)
    st.html(f'<section class="l-mix"><div><h2>{html.escape(t("land_mix_title"))}</h2><p>{html.escape(t("land_mix_text"))}</p></div>'
            f'<div class="l-recipe">{swatch(target, t("land_mix_name"), big=True)}<br>{recipe}</div></section>')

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
