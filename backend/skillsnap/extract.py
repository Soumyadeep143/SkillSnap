"""Turn an uploaded document or pasted text into addressable lines."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Iterable

SECTION_ALIASES: dict[str, str] = {
    "summary": "summary",
    "profile": "summary",
    "objective": "summary",
    "about": "summary",
    "experience": "experience",
    "work experience": "experience",
    "professional experience": "experience",
    "employment": "experience",
    "employment history": "experience",
    "projects": "projects",
    "project experience": "projects",
    "skills": "skills",
    "technical skills": "skills",
    "core skills": "skills",
    "technologies": "skills",
    "tech stack": "skills",
    "toolkit": "skills",
    "education": "education",
    "certifications": "education",
    "achievements": "achievements",
    "awards": "achievements",
    "requirements": "requirements",
    "required": "requirements",
    "must have": "requirements",
    "must-have": "requirements",
    "what you will need": "requirements",
    "qualifications": "requirements",
    "preferred": "preferred",
    "preferred qualifications": "preferred",
    "nice to have": "preferred",
    "bonus": "preferred",
    "bonus points": "preferred",
    "good to have": "preferred",
    "responsibilities": "responsibilities",
    "what you will do": "responsibilities",
    "about the role": "responsibilities",
}

BULLET = re.compile(r"^\s*(?:[-–—•*·]|\d+[.)])\s+")

# A .docx is a zip; an encrypted one, or an old binary .doc renamed, is an OLE
# container. Distinguishing them lets the refusal say which it is.
ZIP_MAGIC = b"PK\x03\x04"
OLE_MAGIC = b"\xd0\xcf\x11\xe0"
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class UnsupportedFormat(ValueError):
    pass


class EmptyDocument(ValueError):
    pass


@dataclass
class Line:
    index: int
    text: str
    is_bullet: bool
    section: str | None
    is_heading: bool

    def as_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "text": self.text,
            "is_bullet": self.is_bullet,
            "section": self.section,
            "is_heading": self.is_heading,
        }


def _clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")
    return text


def _docx_text(data: bytes) -> str:
    """Plain text from a .docx, by reading word/document.xml out of the zip.

    Standard library only, on purpose: a resume parser should not pull a new
    dependency, and therefore a new advisory surface, into the request path for
    this. Bullets are reconstructed from the paragraph's list properties, so the
    existing section and bullet detection works on the result unchanged.
    """
    import zipfile
    from xml.etree import ElementTree

    if data.startswith(OLE_MAGIC):
        raise UnsupportedFormat(
            "That .docx is password protected, or it is an old .doc renamed. Remove the password, or export "
            "it as a PDF, or paste the text."
        )
    if not data.startswith(ZIP_MAGIC):
        raise UnsupportedFormat("That file is named .docx but is not a Word document. Export it as a PDF, or paste the text.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            try:
                xml = archive.read("word/document.xml")
            except KeyError as exc:
                raise UnsupportedFormat(
                    "That .docx has no document body. It may be a template or a renamed file; export it again, "
                    "or paste the text."
                ) from exc
    except zipfile.BadZipFile as exc:
        raise UnsupportedFormat("That .docx could not be opened; it may be damaged. Export it again, or paste the text.") from exc

    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError as exc:
        raise UnsupportedFormat("That .docx has an unreadable document body; export it again, or paste the text.") from exc

    lines: list[str] = []
    for paragraph in root.iter(f"{WORD_NS}p"):
        text = "".join(node.text or "" for node in paragraph.iter(f"{WORD_NS}t")).strip()
        properties = paragraph.find(f"{WORD_NS}pPr")
        is_list = False
        if properties is not None:
            if properties.find(f"{WORD_NS}numPr") is not None:
                is_list = True
            style = properties.find(f"{WORD_NS}pStyle")
            if style is not None and "List" in (style.get(f"{WORD_NS}val") or ""):
                is_list = True
        if text and is_list:
            text = f"- {text}"
        lines.append(text)
    return "\n".join(lines)


def extract_text(data: bytes, filename: str) -> str:
    """Plain text from a PDF, or a UTF-8 text file."""
    name = (filename or "").lower()
    if not data or not data.strip():
        raise EmptyDocument("That file is empty")
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:  # pragma: no cover - dependency is pinned
            raise UnsupportedFormat("PDF support is unavailable on this deployment") from exc
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception as exc:  # noqa: BLE001
                    raise UnsupportedFormat("This PDF is password protected") from exc
            pages = [page.extract_text() or "" for page in reader.pages]
        except UnsupportedFormat:
            raise
        except Exception as exc:  # noqa: BLE001
            raise UnsupportedFormat("This PDF could not be read; export it again or paste the text") from exc
        text = "\n".join(pages)
        if not text.strip():
            raise EmptyDocument(
                "No text could be extracted from that PDF. It is probably a scan; paste the text instead."
            )
        return _clean(text)

    if name.endswith(".docx"):
        text = _docx_text(data)
        if not text.strip():
            raise EmptyDocument(
                "No text could be extracted from that .docx. If the text is inside images, export it as a PDF "
                "with text or paste the text instead."
            )
        return _clean(text)

    if name.endswith((".txt", ".md", ".text")) or name == "":
        try:
            return _clean(data.decode("utf-8"))
        except UnicodeDecodeError:
            return _clean(data.decode("latin-1", errors="replace"))

    raise UnsupportedFormat("Upload a PDF or a .txt file, or paste the text")


def _heading_key(text: str) -> str | None:
    cleaned = re.sub(r"[^a-z& ]", " ", text.lower()).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned or None


def to_lines(text: str) -> list[Line]:
    raw_lines = [line.strip() for line in text.split("\n")]
    lines: list[Line] = []
    section: str | None = None
    index = 0
    for raw in raw_lines:
        if not raw:
            continue
        key = _heading_key(raw)
        is_heading = False
        if key and len(raw) <= 48:
            mapped = SECTION_ALIASES.get(key)
            if mapped:
                section = mapped
                is_heading = True
        lines.append(
            Line(
                index=index,
                text=raw,
                is_bullet=bool(BULLET.match(raw)),
                section=section,
                is_heading=is_heading,
            )
        )
        index += 1
    if not lines:
        raise EmptyDocument("That document has no readable lines")
    return lines


def sections_present(lines: Iterable[Line]) -> list[str]:
    seen: list[str] = []
    for line in lines:
        if line.section and line.section not in seen:
            seen.append(line.section)
    return seen
