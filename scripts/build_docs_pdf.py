"""Génère les PDF de la documentation : docs/*.md → docs/pdf/*.pdf.

Utilisation (depuis la racine du projet, environnement virtuel activé) :

    pip install -r requirements-dev.txt
    python scripts/build_docs_pdf.py            # régénère seulement les PDF dont les sources ont changé
    python scripts/build_docs_pdf.py --force    # régénère tous les PDF

Produit :
  - un PDF par fichier docs/phase-N-*.md, plus demarrage-rapide.pdf, guide-demo.pdf, plan-du-site.pdf et
    comptes-de-demonstration.pdf ;
  - documentation-complete.pdf : page de garde, table des matières (avec numéros
    de page et liens), le démarrage rapide, toutes les phases dans l'ordre, le guide de
    démonstration, puis le plan du site en annexe.

Génération déterministe :
  - la date (page de garde et métadonnées) est celle du dernier commit qui a modifié les
    sources du PDF ; si ces sources ont des modifications non commitées, c'est la date du jour
    (celle du commit qui va suivre) ;
  - un PDF n'est régénéré que si ses sources, le script, la bibliothèque Mermaid ou la date
    ont changé : leurs empreintes sont enregistrées dans docs/pdf/build-manifest.json.

Génération hors ligne : la bibliothèque Mermaid est copiée dans scripts/vendor/mermaid/ et
toute requête réseau du navigateur est bloquée pendant l'impression.

Le PDF est imprimé par un navigateur Chromium piloté par Playwright :
  1. la variable d'environnement DOCS_PDF_BROWSER (chemin d'un exécutable), si elle existe ;
  2. sinon le Chromium de Playwright, s'il a été installé (python -m playwright install chromium) ;
  3. sinon Microsoft Edge (toujours présent sous Windows) ou Google Chrome.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import io
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright
from pygments import highlight as pygments_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
OUTPUT_DIR = DOCS_DIR / "pdf"

PROJECT_TITLE = "Plateforme de blog multi-utilisateurs"
COURSE = "Projet de Programmation web – ESPRIT"
AUTHORS = ("Ahmed Ben Arfa", "Hager Khlas")
REPO_URL = "https://github.com/AhmedBenArfa/django-blog-platform"
SCRIPT_PATH = Path(__file__).resolve()
MERMAID_VERSION = "11.17.2"
MERMAID_JS = SCRIPT_PATH.parent / "vendor" / "mermaid" / "mermaid.min.js"  # copie locale (licence MIT)
MANIFEST = OUTPUT_DIR / "build-manifest.json"
COMPLETE_PDF = "documentation-complete.pdf"
# Documents placés au début de la documentation complète, avant les phases.
FRONT_DOCS = ("demarrage-rapide",)
# Annexes de la documentation complète, placées après le guide de démonstration.
APPENDIX_DOCS = ("plan-du-site",)
# Documents qui ont leur propre PDF mais ne font pas partie de la documentation complète.
STANDALONE_DOCS = ("comptes-de-demonstration",)

MONTHS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)

# Langages des blocs de code (```django, ```powershell…) → lexers Pygments.
LEXER_ALIASES = {
    "django": "html+django",
    "bat": "batch",
    "js": "javascript",
    "sh": "bash",
}

# Marges des pages de contenu (l'en-tête et le pied de page s'y logent).
PAGE_MARGINS = {"top": "20mm", "bottom": "18mm", "left": "16mm", "right": "16mm"}


# --- Documents ---------------------------------------------------------------------


@dataclass
class Document:
    key: str  # nom du fichier sans extension, ex. « phase-4-articles »
    path: Path
    title: str = ""
    body_html: str = ""
    headings: list[tuple[int, str, str]] = field(default_factory=list)  # (niveau, id, texte)
    in_complete: bool = True  # inclus dans documentation-complete.pdf ?

    @property
    def pdf_name(self) -> str:
        return f"{self.key}.pdf"


def collect_documents() -> list[Document]:
    """Les phases dans l'ordre numérique (phase-1 … phase-9), puis le guide de démonstration."""

    def phase_number(path: Path) -> int:
        return int(re.match(r"phase-(\d+)-", path.name).group(1))

    phases = sorted(DOCS_DIR.glob("phase-*.md"), key=phase_number)
    documents = [Document(key=key, path=DOCS_DIR / f"{key}.md") for key in FRONT_DOCS if (DOCS_DIR / f"{key}.md").exists()]
    documents += [Document(key=p.stem, path=p) for p in phases]
    guide = DOCS_DIR / "guide-demo.md"
    if guide.exists():
        documents.append(Document(key=guide.stem, path=guide))
    for key in APPENDIX_DOCS:
        appendix = DOCS_DIR / f"{key}.md"
        if appendix.exists():
            documents.append(Document(key=key, path=appendix))
    for key in STANDALONE_DOCS:
        standalone = DOCS_DIR / f"{key}.md"
        if standalone.exists():
            documents.append(Document(key=key, path=standalone, in_complete=False))
    return documents


# --- Markdown → HTML -----------------------------------------------------------------


def highlight_code(code: str, lang: str, _attrs) -> str:
    """Colore un bloc de code avec Pygments ; les blocs ```mermaid sont laissés au navigateur."""
    lang = (lang or "").strip().lower()
    if lang == "mermaid":
        return f'<pre class="mermaid">{html.escape(code)}</pre>\n'
    try:
        lexer = get_lexer_by_name(LEXER_ALIASES.get(lang, lang)) if lang else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    inner = pygments_highlight(code, lexer, HtmlFormatter(nowrap=True))
    # Une chaîne qui commence par « <pre » est utilisée telle quelle par markdown-it.
    return f'<pre class="highlight"><code class="block">{inner}</code></pre>\n'


def build_markdown_renderer() -> MarkdownIt:
    # Mode CommonMark + tableaux : même interprétation que GitHub (listes imbriquées, etc.).
    md = MarkdownIt("commonmark", {"html": False, "highlight": highlight_code})
    md.enable(["table", "strikethrough"])
    md.use(anchors_plugin, min_level=1, max_level=3)  # identifiants sur les titres
    return md


# Ligne de navigation « [← Sommaire de la documentation](README.md) » : inutile dans un PDF.
NAVIGATION_LINE = re.compile(r"^\[← [^\]]*\]\([^)]*\)\s*$", re.MULTILINE)
HEADING = re.compile(r'<h([1-3]) id="([^"]+)">(.*?)</h\1>', re.DOTALL)
TAG = re.compile(r"<[^>]+>")


def strip_tags(text: str) -> str:
    return html.unescape(TAG.sub("", text)).strip()


def render_documents(documents: list[Document]) -> None:
    md = build_markdown_renderer()
    for doc in documents:
        source = NAVIGATION_LINE.sub("", doc.path.read_text(encoding="utf-8"))
        doc.body_html = allow_path_breaks(md.render(source))
        doc.headings = [(int(level), anchor, strip_tags(text)) for level, anchor, text in HEADING.findall(doc.body_html)]
        doc.title = next((text for level, _a, text in doc.headings if level == 1), doc.key)


# --- Liens ---------------------------------------------------------------------------

HREF = re.compile(r'href="([^"]*)"')


def rewrite_links(body: str, doc: Document, documents: list[Document], complete: bool) -> str:
    """Adapte les liens écrits pour GitHub au PDF.

    - entre documents : ancre interne (PDF complet) ou PDF voisin (PDF séparé) ;
    - vers le README du projet ou un autre fichier : page GitHub du dépôt ;
    - liens web : inchangés.
    """
    keys = {d.key for d in documents}
    in_complete = {d.key for d in documents if d.in_complete}

    def github(path: str, fragment: str) -> str:
        url = f"{REPO_URL}/blob/main/{path}"
        # markdown-it a déjà encodé les accents de l'URL : on décode avant de réencoder
        # pour ne pas obtenir « %25C3%25A9 » au lieu de « %C3%A9 ».
        return f"{url}#{quote(unquote(fragment))}" if fragment else url

    def replace(match: re.Match) -> str:
        target = html.unescape(match.group(1))
        if re.match(r"^[a-z]+:", target):  # http:, https:, mailto:
            return match.group(0)
        path, _, fragment = target.partition("#")
        if not path:  # ancre dans le même document
            new = f"#{doc.key}--{fragment}" if complete else f"#{fragment}"
        elif path.endswith(".md") and Path(path).stem in keys and "/" not in path:
            other = Path(path).stem
            if complete and other in in_complete:
                new = f"#{other}--{fragment}" if fragment else f"#{other}"
            else:
                new = Path(path).with_suffix(".pdf").name
        elif path == "README.md":  # sommaire de docs/ : remplacé par la table des matières
            new = "#table-des-matieres" if complete else github("docs/README.md", fragment)
        else:  # fichier du dépôt, relatif à docs/ (ex. ../README.md)
            repo_path = (Path("docs") / path).as_posix()
            repo_path = os.path.normpath(repo_path).replace("\\", "/")
            new = github(repo_path, fragment)
        return f'href="{html.escape(new, quote=True)}"'

    return HREF.sub(replace, body)


INLINE_CODE = re.compile(r"<code>(.*?)</code>", re.DOTALL)


def allow_path_breaks(body: str) -> str:
    """Autorise un retour à la ligne après chaque « / » des chemins écrits en code
    (sinon un nom de fichier trop long est coupé au milieu d'un mot dans les tableaux).

    Les blocs de code ne sont pas concernés : leur balise est « <code class="block"> »,
    alors qu'un code en ligne est un simple « <code> » (sans balises à l'intérieur).
    """
    return INLINE_CODE.sub(lambda m: "<code>" + m.group(1).replace("/", "/<wbr>") + "</code>", body)


def prefix_ids(body: str, key: str) -> str:
    """Rend les identifiants uniques dans le PDF complet (plusieurs documents ont les mêmes titres)."""
    return re.sub(r'(<h[1-3] id=")([^"]+)"', lambda m: f'{m.group(1)}{key}--{m.group(2)}"', body)


# --- Gabarits HTML -------------------------------------------------------------------

CSS = """
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; box-sizing: border-box; }
html { font-size: 10.5pt; }
body { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; line-height: 1.5; color: #212529; margin: 0; }
h1 { font-size: 21pt; color: #0d6efd; border-bottom: 2px solid #0d6efd; padding-bottom: 4px; margin: 0 0 12px; }
h2 { font-size: 14.5pt; color: #1a1d20; border-bottom: 1px solid #dee2e6; padding-bottom: 2px; margin: 22px 0 8px; break-after: avoid; }
h3 { font-size: 11.5pt; color: #343a40; margin: 16px 0 6px; break-after: avoid; }
p, li { orphans: 3; widows: 3; }
p { margin: 6px 0; }
ul, ol { margin: 6px 0; padding-left: 22px; }
li { margin: 2px 0; }
a { color: #0b5ed7; text-decoration: none; }
strong { color: #1a1d20; }
code { font-family: Consolas, "Cascadia Mono", "Courier New", monospace; font-size: 8.8pt;
       background: #eef1f4; color: #b02a37; padding: 1px 4px; border-radius: 3px; }
pre { margin: 8px 0 10px; }
pre.highlight { background: #f8f9fa; border: 1px solid #dee2e6; border-left: 4px solid #0d6efd;
                border-radius: 4px; padding: 8px 10px; white-space: pre-wrap; word-break: break-word;
                font-size: 8.5pt; line-height: 1.42; }
pre.highlight code { background: none; color: inherit; padding: 0; font-size: inherit; }
pre.mermaid { text-align: center; break-inside: avoid; margin: 12px 0; background: none; }
pre.mermaid svg { max-width: 100%; height: auto; }
table { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 9pt; line-height: 1.38; }
thead { display: table-header-group; }
th { background: #e7f1ff; color: #052c65; font-weight: 600; }
th, td { border: 1px solid #c5ccd3; padding: 4px 6px; vertical-align: top; text-align: left; }
tbody tr:nth-child(even) td { background: #f8f9fa; }
tr { break-inside: avoid; }
td code, th code { font-size: 8.3pt; overflow-wrap: anywhere; }
blockquote { margin: 8px 0; padding: 6px 12px; border-left: 4px solid #adb5bd; background: #f8f9fa; color: #495057; }
hr { border: none; border-top: 1px solid #dee2e6; margin: 16px 0; }
.doc + .doc { break-before: page; }
.toc + .doc { break-before: page; }
/* Table des matières */
.toc-title { font-size: 21pt; color: #0d6efd; font-weight: 600; border-bottom: 2px solid #0d6efd;
             padding-bottom: 4px; margin-bottom: 14px; }
.toc ul { list-style: none; padding: 0; margin: 0; }
.toc li { margin: 0; }
.toc a { display: flex; align-items: baseline; color: #212529; }
.toc .dots { flex: 1; border-bottom: 1px dotted #adb5bd; margin: 0 6px; transform: translateY(-3px); }
.toc .level-1 { font-weight: 600; font-size: 11pt; margin-top: 10px; }
.toc .level-1 a { color: #0b5ed7; }
.toc .level-2 { font-size: 9.5pt; padding-left: 18px; margin-top: 1px; }
"""

COVER_CSS = """
* { -webkit-print-color-adjust: exact; print-color-adjust: exact; box-sizing: border-box; }
html, body { margin: 0; height: 100%; }
body { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; color: #212529; }
.cover { height: 297mm; display: flex; flex-direction: column; }
.band { background: #0d6efd; color: #fff; padding: 70mm 22mm 18mm; }
.band .kicker { font-size: 12pt; letter-spacing: 2px; text-transform: uppercase; opacity: .85; }
.band h1 { font-size: 30pt; line-height: 1.15; margin: 10px 0 14px; font-weight: 700; }
.band .subtitle { font-size: 14pt; }
.content { flex: 1; padding: 22mm; display: flex; flex-direction: column; }
.label { font-size: 9.5pt; text-transform: uppercase; letter-spacing: 1.5px; color: #6c757d; margin-bottom: 4px; }
.authors { font-size: 16pt; font-weight: 600; margin-bottom: 18px; }
.date { font-size: 12pt; margin-bottom: 18px; }
.stack { font-size: 10.5pt; color: #495057; }
.footer { margin-top: auto; font-size: 9.5pt; color: #6c757d; border-top: 1px solid #dee2e6; padding-top: 8px; }
.footer a { color: #0b5ed7; text-decoration: none; }
"""



def page_html(title: str, body: str) -> str:
    pygments_css = HtmlFormatter(style="default").get_style_defs(".highlight")
    return (
        '<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">'
        f"<title>{html.escape(title)}</title><style>{CSS}{pygments_css}</style></head>"
        f"<body>{body}</body></html>"
    )


def french_date(day: datetime.date) -> str:
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def cover_html(day: datetime.date) -> str:
    authors = " et ".join(AUTHORS)
    body = f"""
    <div class="cover">
      <div class="band">
        <div class="kicker">Documentation technique</div>
        <h1>{html.escape(PROJECT_TITLE).replace("-", "\u2011")}</h1>
        <div class="subtitle">{html.escape(COURSE)}</div>
      </div>
      <div class="content">
        <div class="label">Auteurs</div>
        <div class="authors">{html.escape(authors)}</div>
        <div class="label">Date</div>
        <div class="date">{french_date(day)}</div>
        <div class="label">Technologies</div>
        <div class="stack">Django 5.2 · SQLite · Bootstrap 5.3 · JavaScript natif (fetch)</div>
        <div class="footer">Code source : <a href="{REPO_URL}">{REPO_URL}</a></div>
      </div>
    </div>"""
    return (
        '<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">'
        f"<title>{html.escape(PROJECT_TITLE)}</title><style>{COVER_CSS}</style></head>"
        f"<body>{body}</body></html>"
    )


def header_footer(doc_title: str) -> tuple[str, str]:
    """Gabarits d'en-tête et de pied de page de Chromium (styles obligatoirement en ligne)."""
    style = (
        "font-family: 'Segoe UI', Arial, sans-serif; font-size: 7.5pt; color: #6c757d; width: 100%;"
        " padding: 0 16mm; display: flex; justify-content: space-between;"
    )
    header = (
        f'<div style="{style}"><span>{html.escape(PROJECT_TITLE)}</span>'
        f"<span>{html.escape(doc_title)}</span></div>"
    )
    footer = (
        f'<div style="{style}"><span>{html.escape(" et ".join(AUTHORS))} · ESPRIT</span>'
        '<span>Page <span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
    )
    return header, footer


# --- Impression ----------------------------------------------------------------------


def launch_browser(playwright):
    executable = os.environ.get("DOCS_PDF_BROWSER")
    if executable:
        return playwright.chromium.launch(executable_path=executable)
    failures = []
    for label, options in (
        ("Chromium de Playwright", {}),
        ("Microsoft Edge", {"channel": "msedge"}),
        ("Google Chrome", {"channel": "chrome"}),
    ):
        try:
            browser = playwright.chromium.launch(**options)
            print(f"Navigateur : {label} ({browser.version})")
            return browser
        except PlaywrightError as error:
            failures.append(f"  - {label} : {str(error).splitlines()[0]}")
    sys.exit(
        "Aucun navigateur Chromium trouvé :\n" + "\n".join(failures)
        + "\nInstallez-en un avec : python -m playwright install chromium"
    )


MERMAID_RUN = """async () => {
    mermaid.initialize({ startOnLoad: false, theme: "neutral", securityLevel: "strict",
                         er: { useMaxWidth: true }, fontFamily: "Segoe UI, Arial, sans-serif" });
    await mermaid.run({ querySelector: "pre.mermaid" });
}"""


def block_network(route):
    """Génération hors ligne : toute requête vers Internet est refusée."""
    if route.request.url.startswith(("http://", "https://")):
        route.abort()
    else:
        route.continue_()


def print_pdf(page, document_html: str, **pdf_options) -> bytes:
    page.set_content(document_html, wait_until="load")
    if page.locator("pre.mermaid").count():
        # Mermaid est chargé depuis la copie locale, puis dessine les diagrammes en SVG.
        page.add_script_tag(path=str(MERMAID_JS))
        try:
            page.evaluate(MERMAID_RUN)
        except PlaywrightError as error:
            raise RuntimeError(f"Échec du rendu du diagramme Mermaid : {error}") from error
    page.evaluate("document.fonts.ready")
    return page.pdf(format="A4", print_background=True, **pdf_options)


def content_pdf(page, title: str, body: str, header_title: str) -> bytes:
    header, footer = header_footer(header_title)
    return print_pdf(
        page,
        page_html(title, body),
        margin=PAGE_MARGINS,
        display_header_footer=True,
        header_template=header,
        footer_template=footer,
        outline=True,  # signets générés à partir des titres
        tagged=True,  # PDF balisé (accessibilité)
    )


def pdf_date(day: datetime.date) -> str:
    """Date au format PDF (D:AAAAMMJJ…) : fixe pour une même source, donc reproductible."""
    return f"D:{day:%Y%m%d}000000+00'00'"


def finalize(pdf: bytes | PdfWriter, destination: Path, title: str, day: datetime.date) -> None:
    """Ajoute les métadonnées, ouvre le panneau des signets et enregistre le fichier."""
    writer = pdf if isinstance(pdf, PdfWriter) else PdfWriter(clone_from=PdfReader(io.BytesIO(pdf)))
    writer.add_metadata({
        "/Title": title,
        "/Author": ", ".join(AUTHORS),
        "/Subject": f"{PROJECT_TITLE} — {COURSE}",
        "/Keywords": "Django, documentation, ESPRIT",
        # Dates de la source (et non de la génération) : pas de faux changement à chaque génération.
        "/CreationDate": pdf_date(day),
        "/ModDate": pdf_date(day),
    })
    writer.page_mode = "/UseOutlines"
    with destination.open("wb") as output:
        writer.write(output)


# --- PDF complet : table des matières avec numéros de page ---------------------------------


def outline_pages(pdf: bytes) -> list[tuple[int, str, int]]:
    """Signets du PDF (niveau, titre, numéro de page) dans l'ordre, niveaux 1 et 2 uniquement."""
    reader = PdfReader(io.BytesIO(pdf))
    entries: list[tuple[int, str, int]] = []

    def walk(items, depth):
        for item in items:
            if isinstance(item, list):
                walk(item, depth + 1)
            elif depth <= 2:
                entries.append((depth, item.title.strip(), reader.get_destination_page_number(item) + 1))

    walk(reader.outline, 1)
    return entries


def toc_html(entries: list[tuple[int, str, str]], pages: dict[str, int]) -> str:
    items = []
    for level, anchor, text in entries:
        number = pages.get(anchor, 0)
        items.append(
            f'<li class="level-{level}"><a href="#{html.escape(anchor)}">'
            f'<span class="text">{html.escape(text)}</span><span class="dots"></span>'
            f'<span class="page">{number if number else "00"}</span></a></li>'
        )
    return (
        '<section class="toc" id="table-des-matieres"><div class="toc-title">Table des matières</div>'
        f'<ul>{"".join(items)}</ul></section>'
    )


def build_complete_pdf(
    page, documents: list[Document], all_documents: list[Document], destination: Path, day: datetime.date
) -> None:
    sections = []
    toc_entries: list[tuple[int, str, str]] = []
    for doc in documents:
        body = prefix_ids(rewrite_links(doc.body_html, doc, all_documents, complete=True), doc.key)
        sections.append(f'<section class="doc" id="{doc.key}">{body}</section>')
        toc_entries += [(lvl, f"{doc.key}--{anchor}", text) for lvl, anchor, text in doc.headings if lvl <= 2]
    content = "".join(sections)

    # Deux passes : la première sert à relever les pages de chaque titre (via les signets),
    # la seconde écrit ces numéros dans la table des matières.
    pages: dict[str, int] = {}
    for attempt in range(3):
        pdf = content_pdf(page, PROJECT_TITLE, toc_html(toc_entries, pages) + content, "Documentation complète")
        found = outline_pages(pdf)
        if len(found) != len(toc_entries):
            raise RuntimeError(
                f"Signets inattendus : {len(found)} trouvés pour {len(toc_entries)} titres."
            )
        new_pages = {anchor: number for (_l, anchor, _t), (_d, _ti, number) in zip(toc_entries, found)}
        if new_pages == pages:
            break
        pages = new_pages
    else:
        raise RuntimeError("Les numéros de page de la table des matières ne se stabilisent pas.")

    cover = print_pdf(page, cover_html(day), margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(cover)), import_outline=False)
    writer.append(PdfReader(io.BytesIO(pdf)))  # liens internes et signets conservés
    finalize(writer, destination, f"{PROJECT_TITLE} — Documentation complète", day)


# --- Génération déterministe : date des sources et empreintes -------------------------


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise OSError(result.stderr.strip())
    return result.stdout.strip()


def source_date(paths: list[Path]) -> datetime.date:
    """Date du dernier commit ayant modifié ces fichiers, ou du jour s'ils ont des modifications non commitées."""
    relative = [p.relative_to(ROOT).as_posix() for p in paths]
    try:
        if git("status", "--porcelain", "--", *relative):
            return datetime.date.today()
        last_commit = git("log", "-1", "--format=%cs", "--", *relative)
    except OSError:  # pas de Git (archive téléchargée, par exemple)
        return datetime.date.today()
    return datetime.date.fromisoformat(last_commit) if last_commit else datetime.date.today()


def file_digest(path: Path) -> str:
    # Fins de ligne normalisées : même empreinte sous Windows (CRLF) et Linux (LF).
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def inputs_digest(sources: list[Path], day: datetime.date) -> str:
    parts = [file_digest(SCRIPT_PATH), file_digest(MERMAID_JS), day.isoformat()]
    parts += [f"{p.name}:{file_digest(p)}" for p in sources]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def load_manifest() -> dict[str, str]:
    try:
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


# --- Programme principal ---------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère les PDF de la documentation (docs/*.md → docs/pdf/).")
    parser.add_argument("--force", action="store_true", help="régénère tous les PDF, même à jour")
    args = parser.parse_args()

    if not MERMAID_JS.exists():
        sys.exit(f"Bibliothèque Mermaid introuvable : {MERMAID_JS.relative_to(ROOT)}")
    documents = collect_documents()
    if not documents:
        sys.exit("Aucun document trouvé dans docs/.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()

    # Travaux à faire : (nom du PDF, sources, date, empreinte), puis on ne garde que ceux qui ont changé.
    jobs = [(doc.pdf_name, [doc.path], source_date([doc.path])) for doc in documents]
    complete_sources = [doc.path for doc in documents if doc.in_complete]
    jobs.append((COMPLETE_PDF, complete_sources, source_date(complete_sources)))
    pending = {}
    for name, sources, day in jobs:
        digest = inputs_digest(sources, day)
        if args.force or manifest.get(name) != digest or not (OUTPUT_DIR / name).exists():
            pending[name] = (day, digest)
        else:
            print(f"  {name} : à jour")
    if not pending:
        print("Tous les PDF sont à jour.")
        return

    render_documents(documents)
    with sync_playwright() as playwright:
        browser = launch_browser(playwright)
        page = browser.new_page()
        page.route("**/*", block_network)
        for doc in documents:
            if doc.pdf_name not in pending:
                continue
            day, digest = pending[doc.pdf_name]
            body = rewrite_links(doc.body_html, doc, documents, complete=False)
            pdf = content_pdf(page, doc.title, f'<section class="doc">{body}</section>', doc.title)
            finalize(pdf, OUTPUT_DIR / doc.pdf_name, doc.title, day)
            manifest[doc.pdf_name] = digest
            print(f"  {doc.pdf_name} : généré")
        if COMPLETE_PDF in pending:
            day, digest = pending[COMPLETE_PDF]
            in_complete = [doc for doc in documents if doc.in_complete]
            build_complete_pdf(page, in_complete, documents, OUTPUT_DIR / COMPLETE_PDF, day)
            manifest[COMPLETE_PDF] = digest
            print(f"  {COMPLETE_PDF} : généré")
        browser.close()

    MANIFEST.write_text(json.dumps(dict(sorted(manifest.items())), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PDF générés dans {OUTPUT_DIR.relative_to(ROOT)}{os.sep}")


if __name__ == "__main__":
    main()
