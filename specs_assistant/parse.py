"""Turn 3GPP Word documents into chunks that each belong to exactly one clause."""

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"

# Drawings and text boxes hold figure labels, which are noise without the figure.
SKIPPED_TAGS = {W + "pict", W + "object", W + "drawing", W + "del", W + "pPr", MC + "AlternateContent"}
# "PL" is ASN.1 message code: about half of TS 38.331 and poor search material.
SKIPPED_STYLES = {"PL"}
SKIPPED_TITLES = re.compile(r"^(void|foreword|introduction|change history)\b", re.IGNORECASE)

MAX_CHARS = 1500  # fits the embedding model's 512-token window with room for the header


@dataclass(frozen=True)
class Chunk:
    spec: str  # "38.331"
    version: str  # "18.12.0"
    clause: str  # "5.3.5.8.3"
    title: str  # "T304 expiry (Reconfiguration with sync Failure)"
    path: str  # titles of the parent clauses
    part: int  # long clauses are split into parts 0, 1, 2...
    text: str

    @property
    def search_text(self):
        """Text that gets indexed. The header gives short passages their context."""
        header = f"TS {self.spec} clause {self.clause} {self.title}"
        return f"{header}\n{self.path}\n{self.text}" if self.path else f"{header}\n{self.text}"


def element_text(element):
    if element.tag in SKIPPED_TAGS:
        return ""
    if element.tag in (W + "t", M + "t"):
        return element.text or ""
    if element.tag in (W + "tab", W + "br"):
        return "\t"
    if element.tag == W + "noBreakHyphen":
        return "-"
    return "".join(element_text(child) for child in element)


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def table_lines(table):
    for row in table.iterfind(W + "tr"):
        cells = []
        for cell in row.iterfind(W + "tc"):
            text = clean(" ".join(element_text(p) for p in cell.iter(W + "p")))
            if text:
                cells.append(text)
        if cells:
            yield " | ".join(cells)


def read_blocks(docx):
    """Yield (style name, text) for each paragraph and table row, in order."""
    with zipfile.ZipFile(docx) as archive:
        styles = etree.fromstring(archive.read("word/styles.xml"))
        parser = etree.XMLParser(huge_tree=True)
        body = etree.fromstring(archive.read("word/document.xml"), parser).find(W + "body")
    names = {s.get(W + "styleId"): s.find(W + "name").get(W + "val") for s in styles.iter(W + "style")}

    for element in body:
        if element.tag == W + "p":
            style = element.find(f"{W}pPr/{W}pStyle")
            name = names.get(style.get(W + "val"), "") if style is not None else ""
            yield name, element_text(element)
        elif element.tag == W + "tbl":
            for line in table_lines(element):
                yield "table", line


def split_heading(text, parent_clause):
    """'5.3.5\\tTitle' -> ('5.3.5', 'Title'). Unnumbered headings use their parent's number."""
    numbered = re.match(r"^((?:[A-Z]\.)?\d+[a-z]?(?:\.\d+[a-zA-Z]*)*)\s+(\S.*)$", clean(text))
    if numbered:
        return numbered[1], numbered[2]
    annex = re.match(r"^(Annex [A-Z]+)\b[^:\t]*:?\s*(.*)$", clean(text))
    if annex:
        return annex[1], annex[2]
    return parent_clause, clean(text).lstrip("–- ")


def split_text(lines, limit=MAX_CHARS):
    """Group lines into pieces of at most `limit` characters, breaking between lines."""
    pieces, current = [], ""
    for line in lines:
        while len(line) > limit:  # rare: a single huge paragraph or table row
            cut = line.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if current:
                pieces.append(current)
                current = ""
            pieces.append(line[:cut])
            line = line[cut:].lstrip()
        if current and len(current) + 1 + len(line) > limit:
            pieces.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current.strip():
        pieces.append(current)
    return pieces


def chunk_blocks(blocks, spec, version):
    headings = []  # open headings as (level, clause, title)
    lines = []

    def finish_clause():
        if headings and lines and not any(SKIPPED_TITLES.match(t) for _, _, t in headings):
            _, clause, title = headings[-1]
            path = " > ".join(t for _, _, t in headings[:-1])
            for part, text in enumerate(split_text(lines)):
                yield Chunk(spec, version, clause, title, path, part, text)
        lines.clear()

    for style, raw in blocks:
        heading = re.match(r"heading (\d)$", style, re.IGNORECASE)
        if heading:
            if not clean(raw):
                continue
            yield from finish_clause()
            level = int(heading[1])
            level = 1 if level >= 8 else level  # annexes use heading 8 and 9
            while headings and headings[-1][0] >= level:
                headings.pop()
            parent = headings[-1][1] if headings else ""
            headings.append((level, *split_heading(raw, parent)))
            continue
        text = clean(raw)
        # Before the first heading there is only the cover page and contents.
        if not text or not headings or style in SKIPPED_STYLES:
            continue
        indent = re.match(r"B(\d)$", style)  # B1..B9 are nested list levels
        lines.append("  " * int(indent[1]) + text if indent else text)
    yield from finish_clause()


def parse_folder(folder):
    """Parse one folder made by scripts/download_specs.py, e.g. '38.331_v18.12.0'."""
    folder = Path(folder)
    spec, version = folder.name.split("_v")
    for docx in sorted(folder.glob("*.docx")):
        yield from chunk_blocks(read_blocks(docx), spec, version)
