"""Tests for resume/checkpoint helpers."""

from __future__ import annotations

from unittest import mock

import psycopg

from arangodbtopostgis.resume import (
    CURRENT_STEP_KEY,
    CURRENT_STEP_NUM_KEY,
    CURSOR_KEY,
    DONE_KEY,
    STEP_NUMBERS,
    STEP_ORDER,
    clear_param,
    get_param,
    mark_step_started,
    prepare_step,
    set_param,
    truncate_table,
)


def _fake_conn() -> tuple[mock.MagicMock, mock.MagicMock]:
    conn = mock.MagicMock(spec=psycopg.Connection)
    cursor = mock.Mock()
    conn.cursor.return_value.__enter__.return_value = cursor
    return conn, cursor


def test_get_param_returns_row_values() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.return_value = ("text", 42, True, None)

    result = get_param(conn, "some_key")

    assert result == {
        "value_text": "text",
        "value_int": 42,
        "value_bool": True,
        "value_timestamp": None,
    }
    sql, params = cursor.execute.call_args.args
    assert "public.params" in sql
    assert params == ("some_key",)


def test_get_param_returns_none_when_missing() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.return_value = None
    assert get_param(conn, "missing") is None


def test_set_param_upserts() -> None:
    conn, cursor = _fake_conn()
    set_param(conn, "k", value_text="v", value_int=1)
    sql, params = cursor.execute.call_args.args
    assert "ON CONFLICT (key_name) DO UPDATE" in sql
    assert params == ("k", "v", 1, None)


def test_clear_param_deletes() -> None:
    conn, cursor = _fake_conn()
    clear_param(conn, "k")
    sql, params = cursor.execute.call_args.args
    assert "DELETE FROM public.params" in sql
    assert params == ("k",)


def test_truncate_table_cascades() -> None:
    conn, cursor = _fake_conn()
    truncate_table(conn, "agents")
    sql = cursor.execute.call_args.args[0]
    assert "TRUNCATE TABLE" in sql
    assert '"agents"' in sql
    assert "CASCADE" in sql
    conn.commit.assert_called_once()


def test_mark_step_started_sets_params() -> None:
    conn, cursor = _fake_conn()
    mark_step_started(conn, "agents")
    calls = [c.args for c in cursor.execute.call_args_list]
    assert any("ON CONFLICT" in c[0] for c in calls)
    conn.commit.assert_called_once()


def test_prepare_step_small_step_truncates() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.return_value = None  # no resume cursor
    result = prepare_step(conn, "agents")
    assert result is None
    # truncate should have been called for small step
    assert any("TRUNCATE TABLE" in c.args[0] for c in cursor.execute.call_args_list)


def test_prepare_step_resumable_returns_cursor() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.return_value = ("cursor-value", None, None, None)
    result = prepare_step(conn, "assets")
    assert result == "cursor-value"


def test_prepare_step_done_returns_done() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.return_value = (None, None, True, None)  # value_bool True for done
    result = prepare_step(conn, "assets")
    assert result == "__DONE__"


def test_step_order_and_numbers() -> None:
    assert "agents" in STEP_ORDER
    assert "assets" in STEP_ORDER
    assert STEP_NUMBERS["agents"] == 1
    assert STEP_NUMBERS["assets"] == 8


def test_cursor_key_templates() -> None:
    assert CURSOR_KEY.format(step="assets") == "sync_cursor:assets"
    assert DONE_KEY.format(step="assets") == "sync_done:assets"
    assert CURRENT_STEP_KEY == "sync_current_step"
    assert CURRENT_STEP_NUM_KEY == "sync_current_step_num"
