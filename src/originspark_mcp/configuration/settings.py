"""Pydantic settings and cross-environment root discovery."""

from __future__ import annotations

import json
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _looks_like_repo_root(candidate: Path) -> bool:
    return (candidate / "skills").is_dir() and (candidate / "config" / "defaults.json").is_file()


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the OriginSpark-MCP root containing canonical skills and config.

    Checks in order:
    1. ``ORIGINSPARK_ROOT`` environment variable
    2. Source checkout parents from ``start`` or this module file
    3. Installed wheel shared data at ``sys.prefix/share/originspark_mcp``
    4. ``sys.base_prefix/share/originspark_mcp``
    5. Current working directory
    """
    env_root = os.environ.get("ORIGINSPARK_ROOT", "").strip()
    if env_root:
        candidate = Path(env_root).expanduser().resolve()
        if _looks_like_repo_root(candidate):
            return candidate

    anchor = (start or Path(__file__)).resolve()
    for parent in [anchor, *anchor.parents]:
        if _looks_like_repo_root(parent):
            return parent

    for prefix in (Path(sys.prefix), Path(sys.base_prefix)):
        shared = (prefix / "share" / "originspark_mcp").resolve()
        if _looks_like_repo_root(shared):
            return shared

    cwd = Path.cwd().resolve()
    if _looks_like_repo_root(cwd):
        return cwd

    return Path(__file__).resolve().parents[3]


def load_defaults(repo_root: Path | None = None) -> dict[str, Any]:
    """Load default configuration JSON from ``config/defaults.json``."""
    root = repo_root or find_repo_root()
    defaults_path = root / "config" / "defaults.json"
    if not defaults_path.is_file():
        return {}
    return json.loads(defaults_path.read_text(encoding="utf-8"))


class BudgetSettings(BaseModel):
    """Asset byte-size budgets."""

    svgSymbol: int = 10240
    svgHorizontalLogo: int = 20480
    svgFavicon: int = 5120
    heroBannerWebp: int = 204800
    mobileHeroBannerWebp: int = 102400
    dotLottie: int = 30720
    lottieJson: int = 65536
    ogBannerPng: int = 524288
    guidelinesPdf: int = 10485760


class SecuritySettings(BaseModel):
    """Security and upload guardrails."""

    maxUploadBytes: int = 26_214_400  # 25 MiB
    allowedExtensions: list[str] = Field(
        default_factory=lambda: [
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".avif",
            ".svg",
            ".ico",
            ".icns",
            ".pdf",
        ]
    )
    enforcePathConfinement: bool = True
    sanitizeSvg: bool = True


class QualitySettings(BaseModel):
    """WCAG and anti-generic QA thresholds."""

    wcagMinimumContrastAA: float = 4.5
    wcagLargeTextMinimumContrastAA: float = 3.0
    antiGenericPolicy: bool = True
    rejectRasterInSvg: bool = True


class Settings(BaseSettings):
    """Runtime settings for OriginSpark-MCP with ``ORIGINSPARK_`` env overrides."""

    model_config = SettingsConfigDict(
        env_prefix="ORIGINSPARK_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    transport: str = "stdio"
    host: str = "127.0.0.1"
    port: int = 8765
    mcp_path: str = "/mcp"
    log_level: str = "INFO"
    workspace: str | None = None
    root: str | None = None
    max_upload_bytes: int | None = None

    budgets: BudgetSettings = Field(default_factory=BudgetSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    quality: QualitySettings = Field(default_factory=QualitySettings)

    @property
    def repo_root(self) -> Path:
        if self.root:
            candidate = Path(self.root).expanduser().resolve()
            if _looks_like_repo_root(candidate):
                return candidate
        return find_repo_root()

    @property
    def workspace_root(self) -> Path:
        if self.workspace:
            return Path(self.workspace).expanduser().resolve()
        return Path.cwd().resolve()

    @property
    def skills_dir(self) -> Path:
        return self.repo_root / "skills"

    @property
    def config_dir(self) -> Path:
        return self.repo_root / "config"

    @property
    def effective_max_upload_bytes(self) -> int:
        if self.max_upload_bytes is not None and self.max_upload_bytes > 0:
            return self.max_upload_bytes
        return self.security.maxUploadBytes

    @classmethod
    def from_defaults(cls, repo_root: Path | None = None, **overrides: Any) -> Settings:
        root = repo_root or find_repo_root()
        defaults = load_defaults(root)
        server_cfg = defaults.get("server", {})
        init_kwargs: dict[str, Any] = {
            "budgets": BudgetSettings(**defaults.get("budgets", {})),
            "security": SecuritySettings(**defaults.get("security", {})),
            "quality": QualitySettings(**defaults.get("quality", {})),
        }
        env_mapping = {
            "transport": ("ORIGINSPARK_TRANSPORT", server_cfg.get("transport", "stdio")),
            "host": ("ORIGINSPARK_HOST", server_cfg.get("host", "127.0.0.1")),
            "port": ("ORIGINSPARK_PORT", server_cfg.get("port", 8765)),
            "mcp_path": ("ORIGINSPARK_MCP_PATH", server_cfg.get("path", "/mcp")),
            "log_level": ("ORIGINSPARK_LOG_LEVEL", server_cfg.get("logLevel", "INFO")),
        }
        for field_name, (env_var, default_val) in env_mapping.items():
            if env_var not in os.environ:
                init_kwargs[field_name] = default_val
        init_kwargs.update({k: v for k, v in overrides.items() if v is not None})
        return cls(**init_kwargs)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings.from_defaults()
