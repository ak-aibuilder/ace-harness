"""Local Postgres connections and ordered schema migrations."""

import os
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TypedDict

import psycopg
from dotenv import load_dotenv
from langgraph.store.postgres import PostgresStore
from psycopg import sql

ROLES = ("catalog", "cart", "harness", "sim", "memory", "enrichment", "audit")


def _password(role: str, env: Mapping[str, str]) -> str:
    key = f"{role.upper()}_PASSWORD"
    value = env.get(key, "")
    if not value.strip():
        raise ValueError(f"Set {key}")
    return value


def connect(
    role: str, env: Mapping[str, str] = os.environ
) -> psycopg.Connection[tuple[Any, ...]]:
    """Use one login per capability. Never fall back to a local socket."""
    return psycopg.connect(autocommit=True, **_params(role, env))


class _Params(TypedDict):
    host: str
    port: str
    dbname: str
    user: str
    password: str


def _params(role: str, env: Mapping[str, str]) -> _Params:
    return _Params(
        host="127.0.0.1",
        port=env.get("POSTGRES_PORT") or "5432",
        dbname="ace",
        user=role,
        password=_password(role, env),
    )


@contextmanager
def memory_store(
    env: Mapping[str, str], *, setup: bool = False
) -> Iterator[PostgresStore]:
    role = "postgres" if setup else "memory"
    with psycopg.connect(
        autocommit=True, row_factory=psycopg.rows.dict_row, **_params(role, env)
    ) as conn:
        conn.execute("SET search_path TO memory")
        yield PostgresStore(conn)


def apply_sql(conn: psycopg.Connection[tuple[Any, ...]], directory: Path) -> None:
    files = sorted(directory.glob("*.sql"))
    if not files:
        raise ValueError(f"No SQL migrations in {directory}")
    with conn.transaction():
        conn.execute(
            "CREATE TABLE IF NOT EXISTS public.schema_migrations (name text PRIMARY KEY)"
        )
        applied = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM public.schema_migrations"
            ).fetchall()
        }
        for path in files:
            if path.name not in applied:
                conn.execute(sql.SQL(path.read_text(encoding="utf-8")))
                conn.execute(
                    "INSERT INTO public.schema_migrations VALUES (%s)", (path.name,)
                )


def migrate(env: Mapping[str, str], directory: Path = Path("migrations")) -> None:
    passwords = {role: _password(role, env) for role in ROLES}
    with connect("postgres", env) as conn:
        # The session lock spans ledger creation, concurrent index setup and
        # password rotation. Closing the admin connection releases it on error too.
        # A blocking SELECT can hold a snapshot needed by CREATE INDEX
        # CONCURRENTLY. Poll in autocommit mode so each attempt ends immediately.
        deadline = time.monotonic() + 60
        while conn.execute(
            "SELECT pg_try_advisory_lock(hashtextextended('ace.migrations', 0))"
        ).fetchone() != (True,):
            if time.monotonic() >= deadline:
                raise TimeoutError("Another migration is still running")
            time.sleep(0.2)
        apply_sql(conn, directory)
        # LangGraph builds indexes concurrently and maintains its own version table.
        with memory_store(env, setup=True) as store:
            store.setup()
        with conn.transaction():
            conn.execute("REVOKE ALL ON memory.store_migrations FROM memory")
            for role, password in passwords.items():
                verifier = conn.pgconn.encrypt_password(
                    password.encode(), role.encode(), b"scram-sha-256"
                )
                conn.execute(
                    sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(role), sql.Literal(verifier.decode())
                    )
                )


if __name__ == "__main__":
    load_dotenv(".env", interpolate=False)
    migrate(os.environ)
