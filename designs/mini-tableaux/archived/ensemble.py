"""Une vue de chaque série terminée : ensemble*.png (à lancer après les autres)."""
import re

from commun import HERE, STYLE, photograph

SERIES = {"ensemble-animaux-chics": ("carlin", "corgi", "westie", "cocker", "chat", "lapin")}
for series, names in SERIES.items():
    last = [re.findall(r"<svg.*?</svg>", (HERE / f"{n}.html").read_text("utf-8"), re.S)[-1] for n in names]
    page = HERE / f"{series}.html"
    page.write_text(f'<!doctype html><meta charset="utf-8"><title>Mini-tableaux</title><style>{STYLE}body{{flex-wrap:wrap;gap:28px;width:690px}}div{{width:210px}}</style>'
                    + "".join(f"<div>{s.replace('width=\"186\"', 'width=\"210\"')}</div>" for s in last), encoding="utf-8")
    photograph(page, 754, 690)
