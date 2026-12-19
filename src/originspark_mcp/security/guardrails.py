"""Path confinement, upload verification, magic-byte detection, and SVG sanitization."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from xml.etree import ElementTree as StdET  # nosec B405 - only used for type/serializing after defusedxml parse

from defusedxml import ElementTree as SafeET

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MiB

ALLOWED_UPLOAD_EXTENSIONS = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".avif", ".svg", ".ico", ".icns", ".pdf"}
)

_EXT_TO_SIGNATURES: dict[str, set[str]] = {
    ".png": {"png"},
    ".jpg": {"jpeg"},
    ".jpeg": {"jpeg"},
    ".webp": {"webp"},
    ".avif": {"avif"},
    ".ico": {"ico"},
    ".icns": {"icns"},
    ".pdf": {"pdf"},
    ".svg": {"svg"},
    ".json": {"json"},
    ".zip": {"zip"},
    ".lottie": {"zip"},
}

_DANGEROUS_TAGS = frozenset(
    {"script", "foreignobject", "iframe", "object", "embed", "applet"}
)

_ALLOWED_EXTERNAL_NS = frozenset(
    {
        "http://www.w3.org/2000/svg",
        "http://www.w3.org/1999/xlink",
        "http://www.w3.org/XML/1998/namespace",
    }
)

_EXTERNAL_URL_RE = re.compile(r"(https?:|//|javascript:|vbscript:|data:text/html)", re.IGNORECASE)


class SecurityError(ValueError):
    """Raised when a path, file upload, signature, or SVG fails security validation."""


def ensure_safe_path(
    target_path: str | Path,
    base_dir: str | Path,
    *,
    allow_equal: bool = True,
) -> Path:
    """Confine ``target_path`` strictly inside ``base_dir``.

    Rejects null bytes, directory traversals (``..``), and symlink escapes.
    """
    raw = str(target_path)
    if "\x00" in raw:
        raise SecurityError("Null byte is not permitted in file paths.")

    base_resolved = Path(base_dir).expanduser().resolve()
    candidate = Path(target_path).expanduser()
    if not candidate.is_absolute():
        candidate = base_resolved / candidate
    resolved = candidate.resolve()

    if not allow_equal and resolved == base_resolved:
        raise SecurityError(f"Path must point inside {base_resolved}, not equal to it.")

    if not resolved.is_relative_to(base_resolved):
        raise SecurityError(
            f"Path traversal blocked: '{resolved}' escapes allowed workspace '{base_resolved}'."
        )
    return resolved


def detect_file_signature(source: str | Path | bytes) -> str:
    """Detect the true file format via magic bytes or strict structural parsing."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise SecurityError(f"File does not exist: {path}")
        data = path.read_bytes()
    else:
        data = source

    if not data:
        return "empty"

    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if len(data) >= 12 and data[4:8] == b"ftyp" and data[8:12] in {
        b"avif",
        b"avis",
        b"mif1",
        b"msf1",
    }:
        return "avif"
    if data.startswith(b"\x00\x00\x01\x00"):
        return "ico"
    if data.startswith(b"icns"):
        return "icns"
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        return "zip"

    # Text-based formats: SVG or JSON
    try:
        text = data.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        return "unknown"

    if text.startswith("{") or text.startswith("["):
        try:
            json.loads(text)
            return "json"
        except json.JSONDecodeError:
            pass

    lower_head = text[:512].lower()
    if "<svg" in lower_head and (text.startswith("<") or "xmlns" in lower_head):
        try:
            root = SafeET.fromstring(text.encode("utf-8"))
            tag_local = root.tag.split("}")[-1].lower()
            if tag_local == "svg":
                return "svg"
        except Exception:
            return "unknown"

    return "unknown"


def validate_upload_file(
    file_path: str | Path,
    *,
    base_dir: str | Path | None = None,
    max_bytes: int = MAX_UPLOAD_BYTES,
    allowed_extensions: Iterable[str] = ALLOWED_UPLOAD_EXTENSIONS,
) -> dict[str, str | int]:
    """Validate an input brand file for confinement, size, extension, and magic bytes."""
    path = Path(file_path).expanduser()
    if base_dir is not None:
        path = ensure_safe_path(path, base_dir, allow_equal=False)
    else:
        path = path.resolve()

    if not path.exists() or not path.is_file():
        raise SecurityError(f"Input file does not exist or is not a file: {path}")

    size = path.stat().st_size
    if size <= 0:
        raise SecurityError(f"Input file is empty: {path}")
    if size > max_bytes:
        raise SecurityError(
            f"Input file exceeds maximum allowed size ({size} > {max_bytes} bytes): {path}"
        )

    ext = path.suffix.lower()
    allowed = {e.lower() for e in allowed_extensions}
    if ext not in allowed:
        raise SecurityError(f"Unsupported file extension '{ext}'. Allowed: {sorted(allowed)}")

    detected = detect_file_signature(path)
    expected = _EXT_TO_SIGNATURES.get(ext, set())
    if expected and detected not in expected:
        raise SecurityError(
            f"File signature mismatch for '{path.name}': extension '{ext}' "
            f"does not match detected format '{detected}'."
        )

    return {
        "path": str(path),
        "extension": ext,
        "detected_format": detected,
        "size_bytes": size,
    }


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1].lower()


def _sanitize_element(element: StdET.Element) -> None:
    """Recursively strip unsafe child elements and attributes in-place."""
    to_remove: list[StdET.Element] = []
    for child in list(element):
        if _local_name(child.tag) in _DANGEROUS_TAGS:
            to_remove.append(child)
        else:
            _sanitize_element(child)

    for child in to_remove:
        element.remove(child)

    attrs_to_remove: list[str] = []
    for attr_name, attr_val in list(element.attrib.items()):
        local_attr = _local_name(attr_name)
        val_clean = attr_val.strip()
        if local_attr.startswith("on"):
            attrs_to_remove.append(attr_name)
            continue
        if local_attr in {"href", "xlink:href", "src", "action", "formaction"} and (
            _EXTERNAL_URL_RE.search(val_clean) and val_clean not in _ALLOWED_EXTERNAL_NS
        ):
            attrs_to_remove.append(attr_name)
            continue
        if local_attr == "style" and _EXTERNAL_URL_RE.search(val_clean):
            attrs_to_remove.append(attr_name)

    for attr_name in attrs_to_remove:
        del element.attrib[attr_name]


def sanitize_svg(svg_content: str) -> str:
    """Parse SVG with ``defusedxml`` and strip active/external vectors."""
    if not svg_content or not svg_content.strip():
        raise SecurityError("SVG content is empty.")

    try:
        root = SafeET.fromstring(svg_content.encode("utf-8"))
    except Exception as exc:
        raise SecurityError(f"Invalid or unsafe SVG XML: {exc}") from exc

    if _local_name(root.tag) != "svg":
        raise SecurityError(f"Root element must be <svg>, got <{_local_name(root.tag)}>.")

    _sanitize_element(root)
    StdET.register_namespace("", "http://www.w3.org/2000/svg")
    StdET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    return StdET.tostring(root, encoding="unicode")


def is_svg_pure_and_safe(svg_content: str, *, allow_raster_image: bool = False) -> tuple[bool, list[str]]:
    """Verify SVG parses safely, has no dangerous nodes/attrs, and no embedded raster ``<image>``."""
    issues: list[str] = []
    try:
        root = SafeET.fromstring(svg_content.encode("utf-8"))
    except Exception as exc:
        return False, [f"Malformed or unsafe XML: {exc}"]

    if _local_name(root.tag) != "svg":
        issues.append(f"Root tag is <{_local_name(root.tag)}>, expected <svg>.")

    for elem in root.iter():
        lname = _local_name(elem.tag)
        if lname in _DANGEROUS_TAGS:
            issues.append(f"Forbidden SVG element <{lname}> detected.")
        if not allow_raster_image and lname == "image":
            issues.append("Embedded raster <image> detected inside vector SVG.")

        for attr_name, attr_val in elem.attrib.items():
            lattr = _local_name(attr_name)
            if lattr.startswith("on"):
                issues.append(f"Forbidden inline event handler '{lattr}' detected.")
            if (
                lattr in {"href", "xlink:href", "src", "style"}
                and _EXTERNAL_URL_RE.search(attr_val)
                and attr_val.strip() not in _ALLOWED_EXTERNAL_NS
            ):
                issues.append(f"Forbidden external or script URI in '{lattr}'.")

    return len(issues) == 0, issues
