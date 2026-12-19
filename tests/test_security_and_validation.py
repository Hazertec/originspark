"""Security guardrails and validators unit tests."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from originspark_mcp.security.guardrails import (
    SecurityError,
    detect_file_signature,
    ensure_safe_path,
    is_svg_pure_and_safe,
    sanitize_svg,
    validate_upload_file,
)
from originspark_mcp.storage.workspace import extract_safe_zip, write_text_atomic
from originspark_mcp.validation.validators import (
    ValidationError,
    contrast_ratio,
    hex_to_rgb,
    meets_wcag_aa,
    normalize_hex_color,
)


def test_path_confinement_blocks_traversal_and_null_bytes(tmp_path: Path) -> None:
    allowed = ensure_safe_path("sub/file.png", tmp_path)
    assert allowed == (tmp_path / "sub" / "file.png").resolve()

    with pytest.raises(SecurityError):
        ensure_safe_path("../outside.png", tmp_path)

    with pytest.raises(SecurityError):
        ensure_safe_path("bad\x00path.png", tmp_path)


def test_magic_byte_signature_and_fake_extension_rejected(tmp_path: Path) -> None:
    fake_png = tmp_path / "fake.png"
    fake_png.write_bytes(b"NOT_A_REAL_PNG_FILE")
    assert detect_file_signature(fake_png) == "unknown"

    with pytest.raises(SecurityError, match="signature mismatch"):
        validate_upload_file(fake_png, base_dir=tmp_path)


def test_upload_size_cap_enforced(tmp_path: Path) -> None:
    big_svg = tmp_path / "big.svg"
    big_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/></svg>', encoding="utf-8")
    with pytest.raises(SecurityError, match="exceeds maximum"):
        validate_upload_file(big_svg, base_dir=tmp_path, max_bytes=16)


def test_svg_sanitization_strips_xss_and_external_uris() -> None:
    dirty = (
        '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)">'
        "<script>alert(1)</script>"
        "<foreignObject><body>bad</body></foreignObject>"
        '<iframe src="https://evil.example/x"></iframe>'
        '<a href="javascript:alert(1)" onclick="hack()"><rect width="10" height="10" /></a>'
        '<use href="https://evil.example/ext.svg#id" />'
        "</svg>"
    )
    cleaned = sanitize_svg(dirty)
    assert "<script" not in cleaned.lower()
    assert "foreignobject" not in cleaned.lower()
    assert "<iframe" not in cleaned.lower()
    assert "onload" not in cleaned.lower()
    assert "onclick" not in cleaned.lower()
    assert "javascript:" not in cleaned.lower()
    assert "https://evil.example" not in cleaned.lower()

    pure, issues = is_svg_pure_and_safe(cleaned)
    assert pure is True
    assert issues == []


def test_svg_purity_rejects_embedded_raster_image() -> None:
    raster_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
        '<image href="data:image/png;base64,AAAA" width="10" height="10" />'
        "</svg>"
    )
    pure, issues = is_svg_pure_and_safe(raster_svg, allow_raster_image=False)
    assert pure is False
    assert any("Embedded raster" in i for i in issues)


def test_hex_validation_and_wcag_contrast() -> None:
    assert normalize_hex_color("#abc") == "#AABBCC"
    assert hex_to_rgb("#5C056B") == (92, 5, 107)
    assert contrast_ratio("#FFFFFF", "#0F1021") > 15.0
    assert meets_wcag_aa("#161822", "#FFFFFF") is True
    assert meets_wcag_aa("#CCCCCC", "#FFFFFF") is False

    with pytest.raises(ValidationError):
        hex_to_rgb("#12345")


def test_zip_slip_blocked_and_atomic_write(tmp_path: Path) -> None:
    dest = tmp_path / "out"
    target = write_text_atomic(dest / "hello.txt", "world")
    assert target.read_text(encoding="utf-8") == "world"

    evil_zip = tmp_path / "evil.zip"
    with zipfile.ZipFile(evil_zip, "w") as zf:
        zf.writestr("../../escaped.txt", "owned")

    with pytest.raises(SecurityError):
        extract_safe_zip(evil_zip, dest)
