"""Tests for bounded parallel-export reads."""

from __future__ import annotations

from unittest import mock

from arangodbtopostgis.aql_cursor import AQL_CURSOR_TTL_SECONDS
from arangodbtopostgis.sync_parallel import (
    TRANSFER_WINDOW_SIZE,
    _iter_chunk_docs,
)


def test_transfer_window_size_is_100000() -> None:
    assert TRANSFER_WINDOW_SIZE == 100_000


def test_iter_chunk_docs_fetches_bounded_keyset_pages() -> None:
    db = mock.Mock()
    pages = [
        [{"_key": "b"}, {"_key": "c"}],
        [{"_key": "d"}],
    ]
    db.aql.execute.side_effect = [iter(page) for page in pages]

    docs = list(
        _iter_chunk_docs(
            db,
            "assets",
            lo="a",
            hi="z",
            after="a",
            transfer_window_size=2,
            cursor_batch_size=1,
        )
    )

    assert [doc["_key"] for doc in docs] == ["b", "c", "d"]
    first_call, second_call = db.aql.execute.call_args_list
    for call in (first_call, second_call):
        assert "SORT d._key ASC LIMIT @page_size RETURN d" in call.args[0]
        assert call.kwargs["batch_size"] == 1
        assert call.kwargs["ttl"] == AQL_CURSOR_TTL_SECONDS
    assert first_call.kwargs["bind_vars"] == {
        "page_size": 2,
        "lo": "a",
        "hi": "z",
        "after": "a",
    }
    assert second_call.kwargs["bind_vars"] == {
        "page_size": 2,
        "lo": "a",
        "hi": "z",
        "after": "c",
    }
