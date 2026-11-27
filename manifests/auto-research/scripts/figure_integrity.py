"""Structural integrity checks for paper graphics and editable assets."""
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


def figure_file_error(path: Path) -> str | None:
    """Structural checks only: passing does not certify visible scientific content."""
    data = path.read_bytes()
    if not data:
        return "empty figure file"
    suffix = path.suffix.lower()
    if suffix == ".svg":
        try:
            root = ET.fromstring(data)
        except ET.ParseError:
            return "malformed SVG XML"
        if root.tag != "{http://www.w3.org/2000/svg}svg":
            return "invalid SVG root or namespace"
        if not any(e.tag.split("}")[-1] in {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "image", "use"} for e in root.iter()):
            return "SVG has no graphical elements"
    elif suffix == ".pptx":
        try:
            with zipfile.ZipFile(path) as archive:
                slides = [n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide[0-9]+\.xml", n)]
                if not slides:
                    return "PPTX has no slides"
                ns = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main"}
                for slide in slides:
                    tree = ET.fromstring(archive.read(slide))
                    if not tree.findall(".//p:sp", ns) or not tree.findall(".//p:txBody", ns):
                        return "PPTX slide lacks editable shapes or native text"
        except (zipfile.BadZipFile, ET.ParseError, KeyError):
            return "invalid PPTX package"
    elif suffix == ".pdf":
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            return "invalid PDF envelope"
    elif suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        try:
            from PIL import Image
        except ImportError:
            return "raster decoder missing: install Pillow to verify figure"
        try:
            expected = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".tif": "TIFF", ".tiff": "TIFF"}[suffix]
            with Image.open(path) as im:
                if im.format != expected:
                    return "raster format disagrees with extension"
                im.verify()
            with Image.open(path) as im:
                im.load()
        except (OSError, ValueError, SyntaxError):
            return "corrupt raster figure"
    elif suffix == ".eps":
        if not data.startswith(b"%!PS-Adobe-") or b"BoundingBox:" not in data:
            return "invalid EPS envelope"
    else:
        return "unsupported figure extension"
    return None
