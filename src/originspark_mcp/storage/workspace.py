"""Atomic file writes, isolated job workspaces, and zip-slip-safe ZIP archival."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import uuid
import zipfile
from pathlib import Path
from typing import Any

from originspark_mcp.security.guardrails import SecurityError, ensure_safe_path


def write_bytes_atomic(target_path: str | Path, payload: bytes) -> Path:
    """Atomically write bytes via ``tempfile.mkstemp`` + ``os.replace``."""
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target


def write_text_atomic(target_path: str | Path, content: str, encoding: str = "utf-8") -> Path:
    """Atomically write UTF-8 text via ``write_bytes_atomic``."""
    return write_bytes_atomic(target_path, content.encode(encoding))


def write_json_atomic(target_path: str | Path, payload: Any, *, indent: int = 2) -> Path:
    """Atomically write JSON with consistent formatting."""
    text = json.dumps(payload, indent=indent, ensure_ascii=False) + "\n"
    return write_text_atomic(target_path, text)


def sha256_file(path: str | Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_job_workspace(base_dir: str | Path, job_id: str | None = None) -> dict[str, Path]:
    """Create an isolated job workspace with ``public/brand`` and ``brand-source`` trees."""
    base = Path(base_dir).expanduser().resolve()
    base.mkdir(parents=True, exist_ok=True)
    jid = job_id or f"job-{uuid.uuid4().hex[:12]}"
    job_root = ensure_safe_path(jid, base, allow_equal=False)
    public_brand = job_root / "public" / "brand"
    brand_source = job_root / "brand-source"
    public_brand.mkdir(parents=True, exist_ok=True)
    brand_source.mkdir(parents=True, exist_ok=True)
    return {
        "job_root": job_root,
        "public_brand": public_brand,
        "brand_source": brand_source,
    }


def create_safe_zip(
    source_dirs: list[str | Path],
    zip_path: str | Path,
    *,
    base_root: str | Path | None = None,
) -> dict[str, Any]:
    """Package directories into a verified ZIP archive with SHA-256 manifest."""
    dest = Path(zip_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    root_ref = Path(base_root).resolve() if base_root else None
    fd, tmp_name = tempfile.mkstemp(prefix=".zip_", suffix=".zip", dir=str(dest.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)

    entries: list[dict[str, Any]] = []
    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for src in source_dirs:
                src_path = Path(src).resolve()
                if not src_path.exists():
                    continue
                if src_path.is_file():
                    arc = src_path.relative_to(root_ref) if root_ref else Path(src_path.name)
                    arc_posix = arc.as_posix()
                    zf.write(src_path, arc_posix)
                    entries.append(
                        {
                            "archive_path": arc_posix,
                            "size_bytes": src_path.stat().st_size,
                            "sha256": sha256_file(src_path),
                        }
                    )
                    continue

                for item in sorted(src_path.rglob("*")):
                    if not item.is_file() or item.is_symlink():
                        continue
                    arc = (
                        item.relative_to(root_ref)
                        if root_ref
                        else Path(src_path.name) / item.relative_to(src_path)
                    )
                    arc_posix = arc.as_posix()
                    if arc_posix.startswith("/") or ".." in arc.parts:
                        raise SecurityError(f"Unsafe archive entry path rejected: {arc_posix}")
                    zf.write(item, arc_posix)
                    entries.append(
                        {
                            "archive_path": arc_posix,
                            "size_bytes": item.stat().st_size,
                            "sha256": sha256_file(item),
                        }
                    )
        os.replace(tmp_path, dest)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return {
        "zip_path": str(dest),
        "zip_sha256": sha256_file(dest),
        "zip_size_bytes": dest.stat().st_size,
        "file_count": len(entries),
        "files": entries,
    }


def extract_safe_zip(zip_path: str | Path, dest_dir: str | Path) -> list[Path]:
    """Extract a ZIP archive strictly confined inside ``dest_dir`` (zip-slip safe)."""
    src = Path(zip_path)
    dest = Path(dest_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []

    with zipfile.ZipFile(src, "r") as zf:
        for member in zf.infolist():
            member_name = member.filename
            if member_name.startswith(("/", "\\")) or ":" in member_name:
                raise SecurityError(f"Unsafe absolute archive member: {member_name}")
            target = ensure_safe_path(member_name, dest, allow_equal=False)
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member, "r") as src_stream:
                write_bytes_atomic(target, src_stream.read())
            extracted.append(target)
    return extracted
