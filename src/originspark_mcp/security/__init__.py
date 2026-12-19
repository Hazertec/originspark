"""Security guardrails for path confinement, magic-byte inspection, and SVG sanitization."""

from .guardrails import (
    MAX_UPLOAD_BYTES,
    SecurityError,
    detect_file_signature,
    ensure_safe_path,
    is_svg_pure_and_safe,
    sanitize_svg,
    validate_upload_file,
)

__all__ = [
    "MAX_UPLOAD_BYTES",
    "SecurityError",
    "detect_file_signature",
    "ensure_safe_path",
    "is_svg_pure_and_safe",
    "sanitize_svg",
    "validate_upload_file",
]
