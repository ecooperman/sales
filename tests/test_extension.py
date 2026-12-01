"""The Chrome extension's install page and download: the newest zip in extension/ is what is served (by version number, not by name),
only signed-in people can get it, and the zip we actually ship is whole (its manifest agrees with its name and every file the extension
loads is in it)."""
import io
import json
import re
import zipfile
from pathlib import Path

import pytest

from app import config, extension

ROOT = Path(__file__).resolve().parent.parent


def make_zip(folder: Path, version: str, marker: str = "x"):
    path = folder / f"marketplace-sync-extension-{version}.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("manifest.json", f'{{"version": "{version}"}}')
        z.writestr("marker.txt", marker)
    return path


@pytest.fixture()
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EXTENSION_DIR", tmp_path)
    return tmp_path


def test_the_highest_version_wins_by_number_not_by_name(folder, client):
    make_zip(folder, "0.9.0", "old"), make_zip(folder, "0.10.0", "newest"), make_zip(folder, "0.2.1", "mid")
    info = client.get("/api/extension").json()
    assert info["available"] is True and info["version"] == "0.10.0" and info["filename"] == "marketplace-sync-extension-0.10.0.zip"
    got = client.get(info["download_url"])
    assert got.status_code == 200 and got.headers["content-type"] == "application/zip"
    assert 'filename="marketplace-sync-extension-0.10.0.zip"' in got.headers["content-disposition"] and got.headers["cache-control"] == "no-store"
    assert zipfile.ZipFile(io.BytesIO(got.content)).read("marker.txt") == b"newest"


def test_only_release_named_files_count(folder, client):
    make_zip(folder, "0.3.0")
    (folder / "marketplace-sync-extension-9.9.9.zip.bak").write_text("no")
    (folder / "notes.zip").write_text("no")
    (folder / "marketplace-sync-extension-7.0.0.zip").mkdir()  # a folder with a release's name is not a file
    (folder / "marketplace-sync-extension-latest.zip").write_text("no")
    assert client.get("/api/extension").json()["version"] == "0.3.0"


def test_with_nothing_posted_the_page_says_so_and_the_download_is_a_404(folder, client):
    assert client.get("/api/extension").json() == {"available": False}
    assert client.get("/extension/download").status_code == 404
    assert extension.newest() is None


def test_a_missing_folder_is_the_same_as_an_empty_one(tmp_path, monkeypatch, client):
    monkeypatch.setattr(config, "EXTENSION_DIR", tmp_path / "does-not-exist")
    assert client.get("/api/extension").json() == {"available": False}


def test_the_install_page_walks_through_setup_and_use(folder, client):
    page = client.get("/extension.html")
    assert page.status_code == 200
    text = re.sub(r"<[^>]+>", " ", page.text)
    for needed in ("Developer mode", "Load unpacked", "manifest.json", "CSRF_TRUSTED_ORIGINS", "chrome-extension://nnldcaihgiilipfhnfmkfmdijfpjjohd",
                   "Check the connection to Sales", "Read every conversation again", "hover your mouse", "Meta's terms", "Updating to a new version"):
        assert needed in text, needed
    assert "/extension.js" in page.text


def test_the_page_names_the_id_the_manifest_pins():
    """The extension's address on the page is the one its manifest key produces; if the key ever changed, the page would send people to the wrong id."""
    import base64
    import hashlib

    manifest = ROOT.parent / "chrome-extensions" / "marketplace-sync-chrome-extension" / "manifest.json"
    if not manifest.exists():
        pytest.skip("the extension's repo is not next to this one")
    key = base64.b64decode(json.loads(manifest.read_text())["key"])
    ident = "".join(chr(ord("a") + int(c, 16)) for c in hashlib.sha256(key).hexdigest()[:32])
    assert ident in (ROOT / "templates" / "extension.html").read_text()


def test_the_nav_links_to_the_extension_page():
    assert "/extension.html" in (ROOT / "static" / "nav.js").read_text()


def test_the_zip_we_ship_is_whole():
    """If a zip is committed in extension/, its manifest agrees with its name and every file the extension loads is inside."""
    zips = sorted((ROOT / "extension").glob("marketplace-sync-extension-*.zip"))
    if not zips:
        pytest.skip("no zip posted yet")
    path = extension.newest()[1] if extension.newest() else zips[-1]
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        manifest = json.loads(z.read("manifest.json"))
    assert path.name == f"marketplace-sync-extension-{manifest['version']}.zip"
    needed = {manifest["background"]["service_worker"], manifest["action"]["default_popup"], manifest["options_page"]}
    for script in manifest["content_scripts"]:
        needed.update(script["js"])
    assert needed <= names, sorted(needed - names)
    assert not any(n.startswith("tests/") or n in ("README.md", "release.py", "package.py") for n in names)
