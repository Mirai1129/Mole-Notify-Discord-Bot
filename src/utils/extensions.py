"""Extension discovery.

Discovery is cached (:func:`functools.lru_cache`), so listing extensions
does not re-scan the package on every call.

Trade-off: modules are *not* imported to check for ``setup``. Instead
each candidate ``.py`` file is parsed with :mod:`ast` and accepted only
if it defines a top-level ``def setup`` / ``async def setup``. This
avoids importing every cog (and its third-party imports, e.g. nextcord)
just to list extensions, and avoids executing module-level code during
discovery. The one cost is that a ``setup`` defined dynamically (e.g.
via assignment) would be missed — no module in this repo does that.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import pkgutil
from functools import lru_cache

__all__ = ["is_discoverable_extension", "walk_extensions"]


# Kept as a named tuple so `ruff format` (target py314) does not rewrite
# the except clause into the 3.14-only unparenthesised form.
_PARSE_ERRORS = (OSError, SyntaxError, UnicodeDecodeError)


def _defines_setup(source_path: str) -> bool:
    """Return ``True`` if the file defines a top-level ``setup`` function."""
    try:
        with open(source_path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=source_path)
    except _PARSE_ERRORS:
        return False
    return any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "setup"
        for node in tree.body
    )


def _is_candidate(module_name: str, *, is_package: bool) -> bool:
    if is_package:
        return False
    # Skip private modules (any dotted part starting with "_").
    return not any(part.startswith("_") for part in module_name.split(".")[1:])


def _discover(package: str) -> list[str]:
    module = importlib.import_module(package)
    extensions: list[str] = []
    for module_info in pkgutil.walk_packages(
        module.__path__,
        prefix=f"{package}.",
    ):
        if not _is_candidate(module_info.name, is_package=module_info.ispkg):
            continue
        spec = importlib.util.find_spec(module_info.name)
        origin = spec.origin if spec is not None else None
        if origin is None or not origin.endswith(".py"):
            continue
        if _defines_setup(origin):
            extensions.append(module_info.name)
    return sorted(extensions)


@lru_cache(maxsize=1)
def _discover_cached(package: str) -> tuple[str, ...]:
    return tuple(_discover(package))


def walk_extensions(package: str = "src") -> list[str]:
    """Discover all extensions under ``package`` (cached, sorted).

    Returns a fresh list each call so callers cannot mutate the cache.
    """
    return list(_discover_cached(package))


def is_discoverable_extension(name: str, package: str = "src") -> bool:
    """Return ``True`` when ``name`` is a discoverable extension."""
    return name in walk_extensions(package)
