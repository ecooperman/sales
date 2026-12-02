"""The tutorials (static/tutorials.js) point at the real page by data-tour attributes. When a page is reworked and an attribute goes
missing, a tutorial would silently skip that step - so every target a step uses must exist on the page that step is on (its template
or the scripts that build its content and menu). A tutorial can cross pages: a script says the page it starts on (`page: "/"`) and a
step with `page:` moves it, for that step and the ones after it. A script may only use data-tour selectors, never a styling class."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

# Where each page gets its data-tour attributes: its template, and the scripts that build its content and the menu.
PAGE_SOURCES = {
    "/": [ROOT / "templates" / "index.html", STATIC / "app.js", STATIC / "nav.js"],
    "/pickups.html": [ROOT / "templates" / "pickups.html", STATIC / "pickups.js", STATIC / "nav.js"],
    "/extension.html": [ROOT / "templates" / "extension.html", STATIC / "extension.js", STATIC / "nav.js"],
}
DEFINED = [
    r'data-tour="([\w-]+)"',  # in HTML
    r'"data-tour":\s*"([\w-]+)"',  # Global.el(tag, { "data-tour": "..." })
    r'setAttribute\("data-tour",\s*"([\w-]+)"\)',  # nav.js, on the shared menu once it is built
]
TARGET = re.compile(r"""target:\s*(["'])(.+?)\1""")
# One line per field, in the order written: a script's own `id:` / `page:` (4 spaces in) and a step's `page:` / `target:` (8 or 10 in).
FIELD = re.compile(r"""^( {4}| {8,10})(id|page|target):\s*(["'])(.+?)\3""", re.M)
ONLY_DATA_TOUR = re.compile(r'^\[data-tour="([\w-]+)"\]$')


def tutorials_source():
    return (STATIC / "tutorials.js").read_text()


def defined_names(page):
    names = set()
    for path in PAGE_SOURCES[page]:
        text = path.read_text()
        for pattern in DEFINED:
            names.update(re.findall(pattern, text))
    return names


def steps_with_pages():
    """(tutorial id, page, target) for every step, following the page rules above."""
    out, script, page = [], None, None
    for indent, field, _, value in FIELD.findall(tutorials_source()):
        if field == "id" and len(indent) == 4:
            script, page = value, None
        elif field == "page":
            page = value
        elif field == "target":
            out.append((script, page, value))
    return out


def targets():
    return [m.group(2) for m in TARGET.finditer(tutorials_source())]


def test_scripts_have_steps():
    assert len(targets()) >= 10, "the tutorials should have their steps"


def test_every_target_is_a_data_tour_selector():
    for selector in targets():
        assert ONLY_DATA_TOUR.match(selector), f"{selector}: point at a data-tour attribute, not a class or id (styling changes would break it)"


def test_every_script_says_where_it_starts():
    source = tutorials_source()
    for script, page, _ in steps_with_pages():
        assert page is not None, f'tutorial "{script}": give the script a page: (where step 1 is), so it can be started from any page'
    assert len(steps_with_pages()) == len(targets()), "a step's page: must be written before its target:"
    assert source.count("page:") >= 4


def test_every_target_exists_on_its_page():
    for script, page, selector in steps_with_pages():
        assert page in PAGE_SOURCES, f'tutorial "{script}": no page {page} in this app (PAGE_SOURCES)'
        name = ONLY_DATA_TOUR.match(selector).group(1)
        assert name in defined_names(page), f'tutorial "{script}": data-tour="{name}" is not on {page} (' + ", ".join(p.name for p in PAGE_SOURCES[page]) + ")"


def test_the_pickups_tutorial_crosses_from_items_to_pickups():
    pages = [page for script, page, _ in steps_with_pages() if script == "pickups"]
    assert pages[0] == "/" and pages[-1] == "/pickups.html"


def test_tutorial_ids_are_unique():
    ids = re.findall(r'^    id:\s*"([\w-]+)"', tutorials_source(), flags=re.M)
    assert len(ids) == 4
    assert len(set(ids)) == len(ids)


@pytest.mark.parametrize("page", list(PAGE_SOURCES))
def test_every_page_loads_the_tutorial_files(client, page):
    # every page, so a tutorial can carry on wherever it goes and the menu opens on any page
    html = client.get(page).text
    assert "tutorial.css" in html and "tutorial.js" in html and "tutorials.js" in html
    # the shared wrapper must be there before Sales' own scripts use it
    assert html.index("tutorial.js") < html.index("tutorials.js")


def test_items_page_has_the_menu_entry():
    nav = (STATIC / "nav.js").read_text()
    assert '"Tutorials"' in nav and 'icon: "help"' in nav
