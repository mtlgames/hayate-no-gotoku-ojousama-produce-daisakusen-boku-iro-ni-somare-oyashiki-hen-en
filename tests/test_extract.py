"""Phase 4 extraction tests: table codec literal braces, retail roundtrip and script/ coverage."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import extract  # noqa: E402
from recon import rom_path  # noqa: E402
from tbl import Table  # noqa: E402


def test_table_literal_brace_span_roundtrips():
    table = Table.load(ROOT / "tbl/jp.tbl")
    for source in ("@jお嬢様は@n{3有能シスター}@nをマスターした！", "{3行け！タマ！！}"):
        data = source.encode("cp932")
        text, used = table.decode(data, length=len(data))
        assert text == source
        assert used == len(data)
        assert table.encode(text) == data


def test_retail_extraction_roundtrip_and_coverage():
    if not rom_path().is_file():
        pytest.skip("no dump in rom/")
    assert extract.verify() == 0
