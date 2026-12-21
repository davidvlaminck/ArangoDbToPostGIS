"""Extended tests for resume/checkpoint helpers."""

from __future__ import annotations

from unittest import mock

import psycopg

from arangodbtopostgis.resume import (
    get_resume_cursor,
    mark_step_done,
    save_cursor_and_commit,
)


def _fake_conn() -> tuple[mock.MagicMock, mock.MagicMock]:
    conn = mock.MagicMock(spec=psycopg.Connection)
    cursor = mock.MagicMock()
    conn.cursor.return_value.__enter__.return_value = cursor
    return conn, cursor


def test_get_resume_cursor_non_resumable_step() -> None:
    conn, cursor = _fake_conn()
    result = get_resume_cursor(conn, "agents")
    assert result is None


def test_get_resume_cursor_done_true() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.return_value = (None, None, True, None)
    result = get_resume_cursor(conn, "assets")
    assert result == "__DONE__"


def test_get_resume_cursor_with_cursor() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.side_effect = [
        (None, None, False, None),  # done check
        ("my-cursor", None, None, None),  # cursor check
    ]
    result = get_resume_cursor(conn, "assets")
    assert result == "my-cursor"


def test_get_resume_cursor_no_params() -> None:
    conn, cursor = _fake_conn()
    cursor.fetchone.return_value = None
    result = get_resume_cursor(conn, "assets")
    assert result is None


def test_save_cursor_and_commit() -> None:
    conn, cursor = _fake_conn()
    save_cursor_and_commit(conn, "assets", "my-cursor")
    sql, params = cursor.execute.call_args.args
    assert "ON CONFLICT (key_name) DO UPDATE" in sql
    assert params == ("sync_cursor:assets", "my-cursor", None, None)
    conn.commit.assert_called_once()


def test_mark_step_done_resumable_step() -> None:
    conn, cursor = _fake_conn()
    mark_step_done(conn, "assets")
    calls = [c.args for c in cursor.execute.call_args_list]
    assert any("ON CONFLICT" in c[0] for c in calls)
    assert any("DELETE FROM public.params" in c[0] for c in calls)
    conn.commit.assert_called_once()


def test_mark_step_done_small_step() -> None:
    conn, cursor = _fake_conn()
    mark_step_done(conn, "agents")
    calls = [c.args for c in cursor.execute.call_args_list]
    assert any("DELETE FROM public.params" in c[0] for c in calls)
    assert not any("value_bool" in str(c) for c in calls)
    conn.commit.assert_called_once()
