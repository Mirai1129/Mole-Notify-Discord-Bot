from src.core.config import ROOT


def walk_extensions() -> list[str]:
    """List every module in src/commands and src/events not starting with _."""
    return sorted(
        ".".join(path.relative_to(ROOT).with_suffix("").parts)
        for folder in ("commands", "events")
        for path in (ROOT / "src" / folder).rglob("*.py")
        if not path.name.startswith("_")
    )
