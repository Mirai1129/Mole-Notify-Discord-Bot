from __future__ import annotations

import ast
import importlib
import importlib.util
import pkgutil
from functools import lru_cache

__all__ = ["is_discoverable_extension", "walk_extensions"]


_PARSE_ERRORS = (OSError, SyntaxError, UnicodeDecodeError)


def _defines_setup(source_path: str) -> bool:
    try:
        with open(source_path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=source_path)
    except _PARSE_ERRORS:
        # Keep broken files listed so loading them fails loudly, with a traceback.
        return True
    return any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "setup"
        for node in tree.body
    )


def _is_candidate(module_name: str, *, is_package: bool) -> bool:
    if is_package:
        return False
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
    return list(_discover_cached(package))


def is_discoverable_extension(name: str, package: str = "src") -> bool:
    return name in walk_extensions(package)
