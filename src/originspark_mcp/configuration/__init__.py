"""Configuration and path discovery for OriginSpark-MCP."""

from .settings import Settings, find_repo_root, get_settings, load_defaults

__all__ = ["Settings", "find_repo_root", "get_settings", "load_defaults"]
