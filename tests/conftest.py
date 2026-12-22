import shutil
from pathlib import Path

import duckdb
import pytest

from mdh import DATA
from mdh.generate import generate
from mdh.pipeline import run


@pytest.fixture(scope="session")
def built(tmp_path_factory) -> tuple[Path, dict]:
    """Generate the sources and run the pipeline once, in a temporary folder."""
    data = tmp_path_factory.mktemp("data")
    generate(data)
    summary = run(data, write_reports=data / "reports", quiet=True)
    return data, summary


@pytest.fixture()
def con(built):
    data, _ = built
    c = duckdb.connect(str(data / "mdh.duckdb"), read_only=True)
    yield c
    c.close()
