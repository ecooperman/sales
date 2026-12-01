"""The tutorials (static/tutorials.js) point at the real page by data-tour attributes. When the page is reworked and an attribute goes
missing, a tutorial would silently skip that step - so every target a script uses must exist in the Items page's template or in the
scripts that build its cards and menu. A script may only use data-tour selectors, never a styling class that a restyle would rename."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

# Where the Items page gets its data-tour attributes: its template, and the scripts that build the cards and the menu.
PAGE_SOURCES = [ROOT / "templates" / "index.html", STATIC / "app.js", STATIC / "nav.js"]
DEFINED = [
    r'data-tour="([\w-]+)"',  # in HTML
    r'"data-tour":\s*"([\w-]+)"',  # Global.el(tag, { "data-tour": "..." })
    r'setAttribute\("data-tour",\s*"([\w-]+)"\)',  # nav.js, on the shared menu once it is built
]
TARGET = re.compile(r"""target:\s*(["'])(.+?)\1""")
ONLY_DATA_TOUR = re.compile(r'^\[data-tour="([\w-]+)"\]$')


def tutorials_source():
    return (STATIC / "tutorials.js").read_text()


def defined_names():
    names = set()
    for path in PAGE_SOURCES:
        text = path.read_text()
        for pattern in DEFINED:
            names.update(re.findall(pattern, text))
    return names


def targets():
    return [m.group(2) for m in TARGET.finditer(tutorials_source())]


def test_scripts_have_steps():
    assert len(targets()) >= 10, "the two tutorials should have their steps"


def test_every_target_is_a_data_tour_selector():
    for selector in targets():
        assert ONLY_DATA_TOUR.match(selector), f"{selector}: point at a data-tour attribute, not a class or id (styling changes would break it)"


def test_every_target_exists_in_the_page():
    present = defined_names()
    for selector in targets():
        name = ONLY_DATA_TOUR.match(selector).group(1)
        assert name in present, f'data-tour="{name}" is used by a tutorial step but is nowhere in the Items page (templates/index.html, app.js, nav.js)'


def test_tutorial_ids_are_unique():
    ids = re.findall(r'^    id:\s*"([\w-]+)"', tutorials_source(), flags=re.M)
    assert len(ids) == 2
    assert len(set(ids)) == len(ids)


def test_items_page_loads_the_tutorial_files_and_the_menu_entry(client):
    html = client.get("/").text
    assert "tutorial.css" in html and "tutorial.js" in html and "tutorials.js" in html
    # the shared wrapper must be there before Sales' own scripts use it
    assert html.index("tutorial.js") < html.index("tutorials.js")
    nav = (STATIC / "nav.js").read_text()
    assert '"Tutorials"' in nav and 'icon: "help"' in nav
