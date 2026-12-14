"""Rebuild resume.docx from sample-resume.txt, so the fixture is reproducible.

Word-shaped rather than minimal: all-caps lines become Heading 1 paragraphs and
"- " lines become real numbered list paragraphs, which is how a resume exported
from Word actually stores structure.
"""
import pathlib
import zipfile

HERE = pathlib.Path(__file__).parent
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def paragraph(text: str, style: str = "", bullet: bool = False) -> str:
    properties = ""
    if style:
        properties += f'<w:pStyle w:val="{style}"/>'
    if bullet:
        properties += '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'
    block = f"<w:pPr>{properties}</w:pPr>" if properties else ""
    return f'<w:p>{block}<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def main() -> None:
    lines = (HERE / "sample-resume.txt").read_text().splitlines()
    body = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("- "):
            body.append(paragraph(stripped[2:], bullet=True))
        elif stripped.isupper() and len(stripped) > 2:
            body.append(paragraph(stripped, style="Heading1"))
        else:
            body.append(paragraph(stripped))
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W}"><w:body>{"".join(body)}</w:body></w:document>'
    )
    with zipfile.ZipFile(HERE / "resume.docx", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", CONTENT_TYPES)
        archive.writestr("_rels/.rels", RELS)
        archive.writestr("word/document.xml", document)
    print(f"wrote {HERE / 'resume.docx'}")


if __name__ == "__main__":
    main()
