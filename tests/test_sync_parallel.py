"""Tests for bounded parallel-export reads."""

from __future__ import annotations

from unittest import mock

from arangodbtopostgis.aql_cursor import AQL_CURSOR_TTL_SECONDS
from arangodbtopostgis.sync_parallel import (
    ARANGO_CURSOR_BATCH_SIZE,
    POSTGIS_COPY_BATCH_SIZE,
    TRANSFER_WINDOW_SIZE,
    _iter_chunk_docs,
    load_chunk,
)


def test_transfer_window_size_is_10000() -> None:
    assert TRANSFER_WINDOW_SIZE == 10_000


def test_copy_and_cursor_batches_are_1000() -> None:
    assert POSTGIS_COPY_BATCH_SIZE == 1_000
    assert ARANGO_CURSOR_BATCH_SIZE == 1_000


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


def test_load_chunk_commits_worker_specific_cursor() -> None:
    conn = mock.MagicMock()
    cursor_key = "sync_cursor:assetrelaties:w2"
    docs = [{"_key": "key-1"}]

    with (
        mock.patch("arangodbtopostgis.sync_parallel.get_arango_db"),
        mock.patch(
            "arangodbtopostgis.sync_parallel.get_postgis_connection",
            return_value=conn,
        ),
        mock.patch(
            "arangodbtopostgis.sync_parallel._iter_chunk_docs",
            return_value=iter(docs),
        ),
        mock.patch("arangodbtopostgis.sync_parallel.set_param") as set_param,
    ):
        load_chunk(
            2,
            "prd",
            "prd",
            "assetrelaties",
            "assetrelaties",
            pg_table="assetrelaties",
            columns=("uuid",),
            geom_table=None,
            geom_columns=(),
            geom_map=None,
            transform=lambda doc, lookup: {"uuid": doc["_key"]},
            lookup={},
            cursor_key=cursor_key,
            lo=None,
            hi=None,
            resume_cursor=None,
            pbar=mock.Mock(),
            pbar_lock=mock.MagicMock(),
            batch_size=1,
        )

    set_param.assert_called_once_with(conn, cursor_key, value_text="key-1")
    conn.commit.assert_called_once_with()
