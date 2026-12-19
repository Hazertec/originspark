"""Recursive skill registry discovery, search, validation, and job management."""

from __future__ import annotations

import json
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from originspark_mcp.configuration.settings import find_repo_root

_REQUIRED_META_FIELDS = ("id", "name", "version", "category", "summary", "triggers")


def _resolve_skills_dir(skills_dir: Path | None = None) -> Path:
    return (skills_dir or (find_repo_root() / "skills")).resolve()


def _iter_skill_dirs(base: Path) -> list[Path]:
    """Recursively locate all valid skill folders containing SKILL.md and metadata.json."""
    if not base.is_dir():
        return []
    found: list[Path] = []
    for skill_md in sorted(base.rglob("SKILL.md")):
        skill_dir = skill_md.parent
        if any(part in {"tests", "__pycache__", ".pytest_cache", "references", "examples", "schemas", "templates"} for part in skill_dir.parts):
            continue
        if (skill_dir / "metadata.json").is_file():
            found.append(skill_dir)
    return found


def _build_skill_record(skill_dir: Path, base: Path) -> dict[str, Any]:
    meta_path = skill_dir / "metadata.json"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        meta = {"id": skill_dir.name, "name": skill_dir.name, "error": "Invalid metadata.json"}

    rel = skill_dir.relative_to(base)
    domain = rel.parts[0] if len(rel.parts) >= 2 else "studio"
    return {
        "id": meta.get("id", skill_dir.name),
        "name": meta.get("name", skill_dir.name),
        "version": meta.get("version", "1.0.0"),
        "category": meta.get("category", skill_dir.parent.name if len(rel.parts) >= 2 else "brand"),
        "domain": meta.get("domain", domain),
        "execution_mode": meta.get("execution_mode", "executable" if domain == "studio" else "instructional"),
        "summary": meta.get("summary", ""),
        "triggers": meta.get("triggers", []),
        "aliases": meta.get("aliases", []),
        "path": str(skill_dir),
        "relative_path": rel.as_posix(),
    }


def discover_skills(
    skills_dir: Path | None = None,
    *,
    category: str | None = None,
) -> list[dict[str, Any]]:
    """Discover all canonical skills in ``skills/``, optionally filtered by category or domain."""
    base = _resolve_skills_dir(skills_dir)
    records = [_build_skill_record(d, base) for d in _iter_skill_dirs(base)]
    records.sort(key=lambda r: (0 if r["domain"] == "studio" else 1, r["category"], r["id"]))

    if not category:
        return records

    cat_norm = category.strip().lower()
    if cat_norm in {"all", "*"}:
        return records

    return [
        r
        for r in records
        if r["category"].lower() == cat_norm
        or r["domain"].lower() == cat_norm
        or cat_norm in r.get("relative_path", "").lower().split("/")
    ]


def list_skill_categories(skills_dir: Path | None = None) -> list[dict[str, Any]]:
    """Summarize all skill categories and counts."""
    counts: dict[str, dict[str, Any]] = {}
    for s in discover_skills(skills_dir):
        cat = str(s["category"])
        if cat not in counts:
            counts[cat] = {"category": cat, "domain": s["domain"], "count": 0, "skills": []}
        counts[cat]["count"] += 1
        counts[cat]["skills"].append(s["id"])
    return sorted(counts.values(), key=lambda c: c["category"])


def _discover_all_indexed(base: Path) -> list[dict[str, Any]]:
    records = [_build_skill_record(d, base) for d in _iter_skill_dirs(base)]
    records.sort(key=lambda r: (0 if r["domain"] == "studio" else 1, r["category"], r["id"]))
    return records


def _resolve_config_dir(skills_dir: Path | None = None) -> Path:
    if skills_dir is not None:
        cand = skills_dir.resolve().parent / "config"
        if cand.is_dir():
            return cand
    return (find_repo_root() / "config").resolve()


def load_aliases(skills_dir: Path | None = None) -> dict[str, str]:
    """Load canonical skill aliases from ``config/aliases.json``."""
    aliases_file = _resolve_config_dir(skills_dir) / "aliases.json"
    if not aliases_file.is_file():
        return {}
    try:
        payload = json.loads(aliases_file.read_text(encoding="utf-8"))
        return {str(k).lower(): str(v) for k, v in payload.get("aliases", {}).items()}
    except (OSError, json.JSONDecodeError):
        return {}


def load_source_map(skills_dir: Path | None = None) -> dict[str, Any]:
    """Load canonical source provenance ledger from ``config/source-map.json``."""
    src_file = _resolve_config_dir(skills_dir) / "source-map.json"
    if not src_file.is_file():
        return {}
    try:
        return dict(json.loads(src_file.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return {}


def resolve_skill_alias(skill_id: str, skills_dir: Path | None = None) -> tuple[str, str | None]:
    """Resolve namespaced IDs (``brand/``/``web/``/``legacy/``) and compatibility aliases."""
    raw = skill_id.strip()
    if "/" in raw:
        prefix, _, tail = raw.partition("/")
        if prefix.lower() in {"brand", "web", "studio", "legacy"} and tail:
            raw = tail.strip()
    aliases = load_aliases(skills_dir)
    mapped = aliases.get(raw.lower())
    if mapped and mapped != raw:
        return mapped, raw
    return raw, None


def get_skill_provenance(skill_id: str, skills_dir: Path | None = None) -> dict[str, Any]:
    """Return provenance ledger record for a canonical or aliased skill ID."""
    canonical_id, aliased_from = resolve_skill_alias(skill_id, skills_dir)
    src_map = load_source_map(skills_dir)
    for rec in src_map.get("canonical_sources", []):
        if str(rec.get("canonical_id", "")).lower() == canonical_id.lower():
            out = dict(rec)
            if aliased_from:
                out["resolved_from_alias"] = aliased_from
            return out
    return {
        "canonical_id": canonical_id,
        "resolved_from_alias": aliased_from,
        "source_document": "local-skill",
    }


def resolve_skill_dir(
    skill_id: str,
    skills_dir: Path | None = None,
    *,
    _records: list[dict[str, Any]] | None = None,
) -> Path:
    """Resolve a skill directory by ID, namespace prefix, or compatibility alias."""
    base = _resolve_skills_dir(skills_dir)
    canonical_id, _ = resolve_skill_alias(skill_id, base)
    target = canonical_id.strip().lower()
    for candidate_id in (canonical_id, skill_id.strip()):
        direct = base / candidate_id
        if (direct / "SKILL.md").is_file() and (direct / "metadata.json").is_file():
            return direct
        for domain_folder in ("branding", "web"):
            domain_root = base / domain_folder
            if domain_root.is_dir():
                for cat_dir in domain_root.iterdir():
                    cand = cat_dir / candidate_id
                    if (cand / "SKILL.md").is_file() and (cand / "metadata.json").is_file():
                        return cand
    for rec in (_records if _records is not None else discover_skills(base)):
        if rec["id"].lower() == target or target in [a.lower() for a in rec.get("aliases", [])]:
            return Path(rec["path"])
    raise FileNotFoundError(f"Skill '{skill_id}' not found in {base}.")


def search_skills(
    query: str,
    skills_dir: Path | None = None,
    *,
    category: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Search skills by keyword across id, name, summary, category, domain, and triggers."""
    q = query.strip().lower()
    all_skills = discover_skills(skills_dir, category=category)
    if not q:
        return all_skills[:limit] if limit else all_skills

    tokens = [t for t in q.split() if t]
    scored: list[tuple[int, dict[str, Any]]] = []
    for skill in all_skills:
        triggers_str = " ".join(str(t) for t in skill.get("triggers", [])).lower()
        id_name = f"{skill.get('id', '')} {skill.get('name', '')}".lower()
        haystack = " ".join(
            [
                id_name,
                str(skill.get("category", "")),
                str(skill.get("domain", "")),
                str(skill.get("summary", "")),
                triggers_str,
            ]
        ).lower()
        score = 0
        for tok in tokens:
            if tok in id_name:
                score += 4
            elif tok in triggers_str:
                score += 2
            elif tok in haystack:
                score += 1
        if score > 0:
            scored.append((score, skill))

    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    results = [item[1] for item in scored]
    return results[:limit] if limit else results


def get_skill_details(skill_id: str, skills_dir: Path | None = None) -> dict[str, Any]:
    """Return full metadata, structure inventory, and instructions preview for a skill."""
    base = _resolve_skills_dir(skills_dir)
    skill_dir = resolve_skill_dir(skill_id, base)
    meta_path = skill_dir / "metadata.json"
    skill_md = skill_dir / "SKILL.md"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    instructions = skill_md.read_text(encoding="utf-8")

    subdirs: dict[str, list[str]] = {}
    for sub in ("schemas", "examples", "references", "templates", "scripts", "tests"):
        sub_path = skill_dir / sub
        if sub_path.is_dir():
            subdirs[sub] = sorted(p.name for p in sub_path.iterdir() if p.is_file())
        else:
            subdirs[sub] = []

    return {
        "metadata": meta,
        "files": subdirs,
        "instructions_length": len(instructions),
        "skill_dir": str(skill_dir),
    }


def get_skill_instructions(skill_id: str, skills_dir: Path | None = None) -> str:
    """Read the canonical ``SKILL.md`` markdown prompt for ``skill_id``."""
    base = _resolve_skills_dir(skills_dir)
    skill_dir = resolve_skill_dir(skill_id, base)
    return (skill_dir / "SKILL.md").read_text(encoding="utf-8")


def validate_skill(skill_id: str, skills_dir: Path | None = None) -> dict[str, Any]:
    """Validate skill structure, metadata schema, and content completeness."""
    base = _resolve_skills_dir(skills_dir)
    errors: list[str] = []
    warnings: list[str] = []

    try:
        skill_dir = resolve_skill_dir(skill_id, base)
    except FileNotFoundError as exc:
        return {"skill_id": skill_id, "valid": False, "errors": [str(exc)], "warnings": []}

    skill_md = skill_dir / "SKILL.md"
    meta_path = skill_dir / "metadata.json"

    if not skill_md.is_file():
        errors.append("Missing SKILL.md")
    else:
        md_text = skill_md.read_text(encoding="utf-8").strip()
        if not md_text:
            errors.append("SKILL.md is empty")
        elif len(md_text) < 120:
            errors.append("SKILL.md is too short to be an actionable specialist specification")

    meta: dict[str, Any] = {}
    if not meta_path.is_file():
        errors.append("Missing metadata.json")
    else:
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid metadata.json: {exc}")
        else:
            for req in _REQUIRED_META_FIELDS:
                if req not in meta or not meta[req]:
                    errors.append(f"metadata.json missing required field '{req}'")
            if meta.get("id") and meta["id"] != skill_dir.name:
                errors.append(f"metadata.json id '{meta['id']}' does not match directory '{skill_dir.name}'")

    # Studio root skills require full modular subdirectories; branding skills require no empty dirs
    rel = skill_dir.relative_to(base)
    if len(rel.parts) == 1:
        for subdir in ("schemas", "examples", "references", "tests"):
            sub_path = skill_dir / subdir
            if not sub_path.is_dir():
                errors.append(f"Missing required skill directory '{subdir}/'")
            elif not any(sub_path.iterdir()):
                warnings.append(f"Skill directory '{subdir}/' has no files")
    else:
        for sub_dir in skill_dir.rglob("*"):
            if sub_dir.is_dir() and not any(sub_dir.iterdir()):
                errors.append(f"Empty directory prohibited in skill package: {sub_dir.name}")

    return {
        "skill_id": meta.get("id", skill_dir.name),
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "metadata": meta,
    }


class JobRecord(BaseModel):
    """Tracked execution job for brand analysis/generation/QA."""

    job_id: str
    operation: str
    status: str = "pending"
    created_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    workspace: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None


class JobManager:
    """Thread-safe manager tracking OriginSpark brand execution jobs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}

    def create_job(self, operation: str, *, job_id: str | None = None, workspace: str | None = None) -> JobRecord:
        jid = job_id or f"job-{uuid.uuid4().hex[:12]}"
        record = JobRecord(job_id=jid, operation=operation, status="running", workspace=workspace)
        with self._lock:
            self._jobs[jid] = record
        return record

    def complete_job(self, job_id: str, result: dict[str, Any]) -> JobRecord:
        with self._lock:
            rec = self._jobs[job_id]
            rec.status = "completed"
            rec.result = result
            rec.updated_at = datetime.now(UTC).isoformat()
            return rec

    def fail_job(self, job_id: str, error: str) -> JobRecord:
        with self._lock:
            rec = self._jobs[job_id]
            rec.status = "failed"
            rec.error = error
            rec.updated_at = datetime.now(UTC).isoformat()
            return rec

    def cancel_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            rec = self._jobs.get(job_id)
            if rec is None:
                return None
            if rec.status in ("pending", "running"):
                rec.status = "cancelled"
                rec.updated_at = datetime.now(UTC).isoformat()
            return rec

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self) -> list[JobRecord]:
        with self._lock:
            return list(self._jobs.values())
