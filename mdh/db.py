"""Small DuckDB helpers."""

from __future__ import annotations

import csv
import os
import tempfile
from typing import Iterable, Sequence

import duckdb


def insert(con: duckdb.DuckDBPyConnection, table: str, rows: Iterable[Sequence]) -> None:
    """Bulk insert through a temporary CSV file, much faster than row by row in DuckDB."""
    rows = list(rows)
    if not rows:
        return
    width = len(rows[0])
    fd, path = tempfile.mkstemp(suffix=".csv")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(["" if v is None else v for v in r] for r in rows)
        cols = ", ".join(f"'c{i}': 'VARCHAR'" for i in range(width))
        con.execute(f"INSERT INTO {table} SELECT * FROM read_csv(?, header = false, columns = {{{cols}}}, "
                    f"quote = '\"', escape = '\"')", [path])
    finally:
        os.remove(path)
