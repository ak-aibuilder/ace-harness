"""Migration behavior with no server, Docker or developer secrets."""

import secrets
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from dotenv import dotenv_values

from ace_platform import db

ROLES = ("catalog", "cart", "harness", "sim", "memory", "enrichment", "audit")
KEYS = ["POSTGRES_PASSWORD", *(f"{r.upper()}_PASSWORD" for r in ROLES)]


def credentials() -> dict[str, str]:
    return {key: secrets.token_hex() for key in KEYS}


def test_example() -> None:
    example = dotenv_values(".env.example", interpolate=False)
    for key in [*KEYS, "LITELLM_MASTER_KEY"]:
        assert example[key] == ""
    assert example["POSTGRES_PORT"] == "5432"
    assert example["LITELLM_PORT"] == "4000"


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("value", [None, "", "   "])
def test_invalid_credentials_before_connect(key: str, value: str | None) -> None:
    env = credentials()
    if value is None:
        del env[key]
    else:
        env[key] = value
    with patch("psycopg.connect") as connect, pytest.raises(ValueError, match=key):
        db.migrate(env)
    connect.assert_not_called()


@pytest.mark.parametrize("port", [None, "", "15432"])
def test_bootstrap_and_password_rotation(tmp_path: Path, port: str | None) -> None:
    env = credentials()
    if port is not None:
        env["POSTGRES_PORT"] = port
    (tmp_path / "001.sql").write_text("SELECT 1")
    with (
        patch("psycopg.connect") as connect,
        patch.object(db, "PostgresStore") as store,
    ):
        conn = connect.return_value.__enter__.return_value
        conn.execute.return_value.fetchone.return_value = (True,)
        conn.pgconn.encrypt_password.return_value = b"verifier"
        db.migrate(env, tmp_path)
        args = connect.call_args.kwargs
        assert (
            args["user"] == "postgres" and args["password"] == env["POSTGRES_PASSWORD"]
        )
        assert int(args["port"]) == int(port or "5432")
        assert args["host"] == "127.0.0.1" and args["autocommit"]
        for role in ROLES:
            conn.pgconn.encrypt_password.assert_any_call(
                env[f"{role.upper()}_PASSWORD"].encode(),
                role.encode(),
                b"scram-sha-256",
            )
        assert not any(
            secret in str(conn.execute.call_args_list)
            for secret in env.values()
            if len(secret) > 8
        )
        store.return_value.setup.assert_called_once()


def test_order_and_replay(tmp_path: Path) -> None:
    conn = MagicMock()
    for name in ["003.sql", "001.sql", "002.sql", "ignore.md"]:
        (tmp_path / name).write_text(f"SELECT '{name}'")
    conn.execute.return_value.fetchall.return_value = [("001.sql",)]
    db.apply_sql(conn, tmp_path)
    executed = [
        c.args[0] if isinstance(c.args[0], str) else c.args[0].as_string()
        for c in conn.execute.call_args_list
    ]
    assert [s for s in executed if s.startswith("SELECT '")] == [
        "SELECT '002.sql'",
        "SELECT '003.sql'",
    ]
    assert [c.args[1] for c in conn.execute.call_args_list if len(c.args) > 1] == [
        ("002.sql",),
        ("003.sql",),
    ]


def test_missing_migrations(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="migration"):
        db.apply_sql(MagicMock(), tmp_path)


def test_memory_connection() -> None:
    env = {"MEMORY_PASSWORD": secrets.token_hex()}
    with patch("psycopg.connect") as connect:
        db.connect("memory", env)
        assert connect.call_args.kwargs["password"] == env["MEMORY_PASSWORD"]
        assert connect.call_args.kwargs["user"] == "memory"


def test_busy_migration_lock(tmp_path: Path) -> None:
    with (
        patch("psycopg.connect") as connect,
        patch("time.sleep"),
        patch("time.monotonic", side_effect=[0, 1000]),
    ):
        conn = connect.return_value.__enter__.return_value
        conn.execute.return_value.fetchone.return_value = (False,)
        with pytest.raises(TimeoutError, match="migration"):
            db.migrate(credentials(), tmp_path)
        conn.transaction.assert_not_called()
