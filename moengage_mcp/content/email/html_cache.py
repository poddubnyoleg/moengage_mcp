"""In-memory HTML cache for email templates (15-min TTL)."""

import sys
from pathlib import Path
from typing import Optional

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from moengage_mcp.shared.cache import TTLCache

_html_cache: TTLCache = TTLCache(ttl=900)
_meta_cache: TTLCache = TTLCache(ttl=900)


def cache_html(external_template_id: str, html: str) -> None:
    """Store template HTML in cache."""
    _html_cache.set(external_template_id, html)


def get_cached_html(external_template_id: str) -> Optional[str]:
    """Retrieve cached template HTML, or None if not cached / expired."""
    return _html_cache.get(external_template_id)


def cache_meta(external_template_id: str, meta: dict) -> None:
    """Store template metadata (name/subject/version) alongside the cached HTML."""
    _meta_cache.set(external_template_id, meta)


def get_cached_meta(external_template_id: str) -> Optional[dict]:
    """Retrieve cached template metadata, or None if not cached / expired."""
    return _meta_cache.get(external_template_id)
