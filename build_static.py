"""
/******************************************************************
 *                                                                *
 *   This file generates the static version of the website        *
 *   (used by GitHub Pages) in the "_site" directory.             *
 *                                                                *
 *   Copyright Marmit@ - HowlingByte © 2023                       *
 *   Mozilla Public License 2.0                                   *
 *                                                                *
 ******************************************************************/

Every page is rendered by the Bottle application of main.py, then its links are
adapted to static hosting. The public address of the website can be changed with
the SITE_URL environment variable.
"""

__author__ = "HowlingByte"
__license__ = "MPL 2.0"

import io
import os
import re
import shutil
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit
from wsgiref.util import setup_testing_defaults

from bottle import default_app

import main as website

SITE_URL: str = (
    os.environ.get("SITE_URL") or "https://howlingbyte.github.io/Marmit65"
).rstrip("/")
BASE_PATH: str = urlsplit(SITE_URL).path
OLD_SITE_URL: str = "https://marmit65.live"
OUTPUT: Path = Path("_site")
STATIC_DIRS: tuple[str, ...] = ("css", "fonts", "images", "js")

MAIN_SCRIPT: str = '<script src="/js/main.js"></script>'
SEARCH_SCRIPT: str = '<script src="/js/recherche.js"></script>'


def render(url: str, method: str = "GET", status: int = 200) -> str:
    """
    Function used to get the HTML of a page from the Bottle application.
    """
    parts = urlsplit(url)
    environ: dict = {
        "REQUEST_METHOD": method,
        "PATH_INFO": parts.path,
        "QUERY_STRING": parts.query,
        "CONTENT_TYPE": "application/x-www-form-urlencoded",
        "CONTENT_LENGTH": "0",
        "wsgi.input": io.BytesIO(),
    }
    if method == "POST":
        body = b"recette="
        environ["CONTENT_LENGTH"] = str(len(body))
        environ["wsgi.input"] = io.BytesIO(body)
    setup_testing_defaults(environ)

    received: list[str] = []
    chunks = default_app()(environ, lambda line, *_: received.append(line))
    html = b"".join(chunks).decode("utf-8")
    if not received[0].startswith(str(status)):
        raise RuntimeError(f"{url}: expected status {status}, got {received[0]}")
    return html


def static_path(url: str) -> str:
    """
    Function used to convert a URL of the Bottle application to its static path.
    """
    parts = urlsplit(url)
    if parts.path == "/famille":
        return f"/famille/{parse_qs(parts.query)['id'][0]}/"
    if parts.path == "/404":
        return "/404.html"
    if parts.path == "/" or parts.path.split("/")[1] in STATIC_DIRS:
        return parts.path
    return parts.path.rstrip("/") + "/"


def output_file(path: str) -> Path:
    """
    Function used to get the file served by GitHub Pages for a static path.
    """
    return OUTPUT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))


def write_page(url: str, html: str) -> set[str]:
    """
    Function used to write a page, and return the static paths it links to.
    """
    links: set[str] = set()

    def convert(match: re.Match) -> str:
        attribute, value = match.groups()
        if urlsplit(value).scheme or value.startswith("//"):
            return match.group(0)
        path = static_path(urljoin(url, value))
        links.add(path)
        return f'{attribute}="{BASE_PATH}{path}"'

    html = re.sub(r'\b(href|src|action)="([^"]*)"', convert, html)
    # A static website cannot receive POST requests
    html = html.replace('method="POST"', 'method="GET"')
    html = html.replace(OLD_SITE_URL, SITE_URL)

    file = output_file(static_path(url))
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(html, encoding="utf-8")
    return links


def copy_static_files() -> None:
    """
    Function used to copy the static files and adapt the addresses in the CSS.
    """
    for name in STATIC_DIRS:
        shutil.copytree(Path("static") / name, OUTPUT / name)
    for file in (OUTPUT / "css").glob("*.css"):
        css = file.read_text(encoding="utf-8")
        css = re.sub(r"url\((['\"]?)/(?!/)", rf"url(\1{BASE_PATH}/", css)
        file.write_text(css, encoding="utf-8")


def build() -> None:
    """
    Function used to generate the whole website.
    """
    shutil.rmtree(OUTPUT, ignore_errors=True)
    copy_static_files()

    conn, cur = website.open_sql()
    urls = ["/", "/contact", "/mentions"]
    urls += [f"/famille?id={row[0]}" for row in cur.execute("SELECT ID FROM Famille")]
    urls += [f"/recettes/{row[0]}" for row in cur.execute("SELECT ID FROM Recettes")]
    website.close_sql(cur)
    conn.close()

    links: set[str] = set()
    for url in urls:
        links |= write_page(url, render(url))
    links |= write_page("/404", render("/404", status=404))

    # The search page contains every recipe, recherche.js filters them
    search = render("/chercheRecettes", method="POST")
    if MAIN_SCRIPT not in search:
        raise RuntimeError("main.js not found in the search page")
    search = search.replace(MAIN_SCRIPT, SEARCH_SCRIPT + "\n\t" + MAIN_SCRIPT)
    links |= write_page("/chercheRecettes", search)

    broken = sorted(path for path in links if not output_file(path).is_file())
    if broken:
        raise RuntimeError(f"Broken links: {', '.join(broken)}")
    print(f"{len(urls) + 2} pages generated in {OUTPUT}/ for {SITE_URL}/")


if __name__ == "__main__":
    build()
