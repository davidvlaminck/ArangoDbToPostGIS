"""Tests for key-range partitioning in sync_parallel."""

from __future__ import annotations

from unittest import mock

from arangodbtopostgis.sync_parallel import key_boundaries


def _fake_db(keys: list[str]) -> mock.Mock:
    db = mock.Mock()

    def execute(query: str) -> list[str]:
        if "LENGTH" in query:
            return [str(len(keys))]
        if "LIMIT" in query:
            offset = int(query.split("LIMIT ")[1].split(",")[0])
            return [keys[offset]] if offset < len(keys) else []
        return []

    db.aql.execute.side_effect = execute
    return db


def test_key_boundaries_empty_collection_returns_no_ranges() -> None:
    count, ranges = key_boundaries(_fake_db([]), "assets", 4)
    assert count == 0
    assert ranges == []


def test_key_boundaries_single_worker_returns_full_range() -> None:
    count, ranges = key_boundaries(_fake_db(["a", "b", "c"]), "assets", 1)
    assert count == 3
    assert ranges == [(None, None)]


def test_key_boundaries_partitions_by_key() -> None:
    keys = [f"k{i:03d}" for i in range(10)]
    count, ranges = key_boundaries(_fake_db(keys), "assets", 3)
    assert count == 10
    # 3 workers => 2 boundaries at offsets 3 and 6
    assert ranges == [(None, "k003"), ("k003", "k006"), ("k006", None)]


def test_key_boundaries_more_workers_than_keys() -> None:
    count, ranges = key_boundaries(_fake_db(["a", "b"]), "assets", 4)
    assert count == 2
    # offsets at 0, 0, 1 -> boundaries may duplicate; ensure no crash and sane output
    assert len(ranges) == 4


def test_key_boundaries_two_workers() -> None:
    keys = ["a", "b", "c", "d"]
    count, ranges = key_boundaries(_fake_db(keys), "assets", 2)
    assert count == 4
    # boundary at offset 2 -> "c"
    assert ranges == [(None, "c"), ("c", None)]
