from __future__ import annotations

from pathlib import Path
from typing import Iterable, List


def split_cypher_statements(text: str) -> List[str]:
    statements: List[str] = []
    current: List[str] = []

    for line in text.splitlines():
        stripped = line.strip()

        if not stripped or stripped.startswith("//"):
            continue

        current.append(line)

        if stripped.endswith(";"):
            statement = "\n".join(current).strip()
            if statement.endswith(";"):
                statement = statement[:-1].strip()
            if statement:
                statements.append(statement)
            current = []

    trailing = "\n".join(current).strip()
    if trailing:
        statements.append(trailing)

    return statements


def load_cypher_file(path: Path) -> List[str]:
    text = path.read_text(encoding="utf-8")
    return split_cypher_statements(text)


def iter_cypher_files(directory: Path) -> Iterable[Path]:
    return sorted(directory.glob("*.cypher"))
