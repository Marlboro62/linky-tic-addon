"""Plan des pages (MENUS dans app.js) : chaque page montre une section et des cartes qui existent, et rien n'est oublié."""

import re
from pathlib import Path

WEB = Path(__file__).parents[1] / "linky_tic" / "web"
HTML = (WEB / "index.html").read_text(encoding="utf-8")
JS = (WEB / "app.js").read_text(encoding="utf-8")
PLAN = JS[JS.index("const MENUS = ["):JS.index("const PAGES = ")]
PAGES = [(m[1], m[2]) for m in re.finditer(r'\{ id: "([\w-]+)", nom: "[^"]+".*?section: "(\w+)"[^\n]*', PLAN)]
IDS = set(re.findall(r'\bid="([\w-]+)"', HTML))


def test_sections():
    sections = set(re.findall(r'<section id="(\w+)" class="onglet', HTML))
    assert len(PAGES) == len({p for p, _ in PAGES}) == 26
    assert {s for _, s in PAGES} == sections  # aucune section inaccessible
    vues = JS[JS.index("const VUES = {"):].split("}", 1)[0]
    assert all(re.search(rf"\b{s}\b", vues) for s in sections)


def test_cartes_choisies():
    choisies = set(re.findall(r'"#([\w-]+)"', PLAN))
    assert choisies <= IDS
    # une section partagée entre plusieurs pages ne doit perdre aucune carte
    for section in ("conso", "etat", "production"):
        bloc = HTML[HTML.index(f'<section id="{section}"'):]
        bloc = bloc[:bloc.index("</section>")]
        for carte in re.split(r'\n    <(?:div|details) class="carte', bloc)[1:]:
            assert choisies & set(re.findall(r'\bid="([\w-]+)"', carte)), carte[:200]


def test_icones():
    symboles = set(re.findall(r'<symbol id="i-([\w-]+)"', HTML))
    assert set(re.findall(r'\bic: "([\w-]+)"', PLAN)) <= symboles
    sans_icone = [m[1] for m in re.finditer(r'\{ id: "([\w-]+)", nom: "[^"]+", section:', PLAN)]
    assert {("config" if p == "configuration" else p) for p in sans_icone} <= symboles


def test_balises_repliables():
    assert HTML.count("<details") == HTML.count("</details>") and HTML.count("<div") == HTML.count("</div>")


def test_menu_production_absent_sans_production():
    menu = PLAN[PLAN.index('{ id: "solaire"'):PLAN.index('{ id: "budget"')]
    assert menu.count("section:") == menu.count("cachee: true") == 4  # montré par montrerProduction, si une production est relevée
