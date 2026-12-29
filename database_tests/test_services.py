"""Run explicitly from the repo root against a disposable Compose project."""

import json
import os
import secrets
import subprocess
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import psycopg
import pytest
from dotenv import dotenv_values
from psycopg import sql

from ace_platform import db

PROJECT = "dbtest" + secrets.token_hex(6)
COMPOSE = ["docker", "compose", "--project-name", PROJECT, "--env-file", "/dev/null"]
SERVICES = {"postgres": 5432, "litellm": 4000}


def settings() -> dict[str, str]:
    env = {"PGPASSFILE": os.devnull}
    for key in dotenv_values(".env.example"):
        if key.endswith("_PASSWORD") or key == "LITELLM_MASTER_KEY":
            env[key] = "sk-" + secrets.token_hex(24)
    for service in SERVICES:
        env[f"{service.upper()}_PORT"] = "0"
    return env


def docker_env(env: dict[str, str]) -> dict[str, str]:
    # Keep developer credentials and unrelated Compose projects out of test fixtures.
    inherited = {
        k: v
        for k, v in os.environ.items()
        if k in {"PATH", "HOME", "TMPDIR", "USER", "SSH_AUTH_SOCK"}
        or k.startswith("DOCKER_")
    }
    return {**inherited, **env}


def compose(env: dict[str, str], *args: str) -> str:
    return subprocess.check_output(
        [*COMPOSE, *args], env=docker_env(env), text=True
    ).strip()


@pytest.mark.parametrize("key", ["POSTGRES_PASSWORD", "LITELLM_MASTER_KEY"])
@pytest.mark.parametrize("missing", [True, False])
def test_required(key: str, missing: bool) -> None:
    env = settings()
    if missing:
        env.pop(key, None)
    else:
        env[key] = ""
    result = subprocess.run(
        [*COMPOSE, "config", "--quiet"],
        env=docker_env(env),
        capture_output=True,
        check=False,
    )
    assert result.returncode and key.encode() in result.stderr


@pytest.mark.parametrize("custom", [False, True])
def test_bindings(custom: bool) -> None:
    env = settings()
    for service, target in SERVICES.items():
        key = f"{service.upper()}_PORT"
        if custom:
            env[key] = str(target + 10000)
        else:
            del env[key]
    config = json.loads(compose(env, "config", "--format", "json"))
    for service, target in SERVICES.items():
        (port,) = config["services"][service]["ports"]
        assert port["host_ip"] == "127.0.0.1"
        assert port["target"] == target
        assert int(port["published"]) == target + (10000 if custom else 0)


@pytest.fixture(scope="session")
def services() -> Iterator[dict[str, str]]:
    env = settings()
    try:
        compose(env, "up", "-d", "--wait")
        for service, target in SERVICES.items():
            host, port = compose(env, "port", service, str(target)).split(":")
            assert host == "127.0.0.1" and int(port) not in SERVICES.values()
            env[f"{service.upper()}_PORT"] = port
        yield env
    finally:
        compose(env, "down", "--volumes")


def test_host_auth(services: dict[str, str], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PGPASSWORD", raising=False)
    monkeypatch.delenv("PGSERVICE", raising=False)
    monkeypatch.setenv("PGPASSFILE", os.devnull)
    url = "http://127.0.0.1:" + services["LITELLM_PORT"] + "/v1/models"
    with httpx.Client(trust_env=False) as client:
        for key in [None, "sk-" + secrets.token_hex(), services["LITELLM_MASTER_KEY"]]:
            headers = {"Authorization": f"Bearer {key}"} if key else {}
            status = client.get(url, headers=headers).status_code
            assert status in (
                (200,) if key == services["LITELLM_MASTER_KEY"] else (401, 403)
            )
    for password in [None, secrets.token_hex()]:
        with pytest.raises(psycopg.OperationalError, match="password"):
            psycopg.connect(
                host="127.0.0.1",
                port=services["POSTGRES_PORT"],
                dbname="ace",
                user="postgres",
                password=password,
            )
    with psycopg.connect(
        host="127.0.0.1",
        port=services["POSTGRES_PORT"],
        dbname="ace",
        user="postgres",
        password=services["POSTGRES_PASSWORD"],
    ) as conn:
        assert conn.execute("SELECT 1").fetchone() == (1,)


def test_recreate(services: dict[str, str]) -> None:

    with db.connect("postgres", services) as conn:
        conn.execute("CREATE TABLE public.marker (id int)")
        conn.execute("INSERT INTO public.marker VALUES (42)")
    compose(services, "up", "-d", "--wait", "--force-recreate", "postgres")
    with db.connect("postgres", services) as conn:
        assert conn.execute("SELECT id FROM public.marker").fetchone() == (42,)
    with pytest.raises(psycopg.OperationalError, match="password"):
        db.connect("postgres", dict(services, POSTGRES_PASSWORD=secrets.token_hex()))


@pytest.fixture(scope="session")
def migrated(services: dict[str, str]) -> dict[str, str]:

    # Two cold starts must both succeed, including LangGraph setup.
    with ThreadPoolExecutor(max_workers=2) as pool:
        runs = [pool.submit(db.migrate, services) for _ in range(2)]
        for run in runs:
            run.result()
    return services


def test_schema_replay(migrated: dict[str, str]) -> None:

    with db.connect("catalog", migrated) as conn:
        assert conn.execute(
            "INSERT INTO catalog.products(asin) VALUES ('sample') RETURNING embedding"
        ).fetchone() == (None,)
        conn.execute("UPDATE catalog.products SET embedding = %s", (str([1] * 384),))
        for size in (383, 385):
            with pytest.raises(psycopg.DataError):
                conn.execute(
                    "UPDATE catalog.products SET embedding = %s", (str([1] * size),)
                )
    with db.connect("enrichment", migrated) as conn:
        for score in (0.0, 1.0):
            conn.execute(
                "INSERT INTO catalog.enrichments(asin,source_field,model_alias,prompt_version,grounding_score) VALUES ('sample','title','local','v1',%s)",
                (score,),
            )
        for score in (-0.01, 1.01):
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(
                    "INSERT INTO catalog.enrichments(asin,source_field,model_alias,prompt_version,grounding_score) VALUES ('sample','title','local','v1',%s)",
                    (score,),
                )
    with db.connect("audit", migrated) as conn:
        conn.execute("INSERT INTO catalog.audits(asin) VALUES ('sample')")
    db.migrate(migrated)
    with db.connect("catalog", migrated) as conn:
        assert conn.execute(
            "SELECT source_field,model_alias,prompt_version,grounding_score FROM catalog.enrichments ORDER BY grounding_score"
        ).fetchall() == [("title", "local", "v1", 0), ("title", "local", "v1", 1)]
    with db.connect("postgres", migrated) as conn:
        for schema, names in {
            "catalog": "products product_facets enrichments audits relationships",
            "cart": "carts cart_items decisions",
            "harness": "users sessions eval_cases benchmark_runs",
            "sim": "sizes stock events",
            "memory": "store",
        }.items():
            for name in names.split():
                assert conn.execute(
                    "SELECT to_regclass(%s) IS NOT NULL", (f"{schema}.{name}",)
                ).fetchone() == (True,)


def test_failed_migration(migrated: dict[str, str], tmp_path: Path) -> None:

    (tmp_path / "bad.sql").write_text("CREATE TABLE cart.partial(id int); SELECT 1/0;")
    with db.connect("postgres", migrated) as conn:
        with pytest.raises(psycopg.errors.DivisionByZero):
            db.apply_sql(conn, tmp_path)
        assert conn.execute("SELECT to_regclass('cart.partial')").fetchone() == (None,)
        (tmp_path / "bad.sql").write_text("CREATE TABLE cart.partial(id int)")
        db.apply_sql(conn, tmp_path)
        assert conn.execute(
            "SELECT to_regclass('cart.partial') IS NOT NULL"
        ).fetchone() == (True,)


SCHEMAS = ("catalog", "cart", "harness", "sim", "memory")


@pytest.fixture(scope="session")
def future(migrated: dict[str, str]) -> dict[str, str]:

    with db.connect("postgres", migrated) as conn:
        for schema in SCHEMAS:
            conn.execute(
                sql.SQL(
                    "CREATE TABLE {}.future (id serial PRIMARY KEY, value int)"
                ).format(sql.Identifier(schema))
            )
    return migrated


@pytest.mark.parametrize("role", [*SCHEMAS, "enrichment", "audit"])
def test_future_access(future: dict[str, str], role: str) -> None:

    with db.connect(role, future) as conn:
        for schema in SCHEMAS:
            table = sql.Identifier(schema, "future")
            for verb in [
                "INSERT INTO {} (value) VALUES (1)",
                "UPDATE {} SET value=2",
                "DELETE FROM {}",
                "SELECT * FROM {}",
            ]:
                query = sql.SQL(verb).format(table)
                if role == schema or (
                    schema == "sim"
                    and role in ("catalog", "cart", "harness")
                    and verb.startswith("SELECT")
                ):
                    conn.execute(query)
                else:
                    with pytest.raises(psycopg.errors.InsufficientPrivilege):
                        conn.execute(query)


@pytest.mark.parametrize("sizes", [[], ["S"], ["S", "M"]])
def test_stock_upgrade(migrated: dict[str, str], sizes: list[str]) -> None:
    # Rebuild the pre-upgrade schema inside a transaction that always rolls back.
    with (
        db.connect("postgres", migrated) as conn,
        conn.transaction(force_rollback=True),
    ):
        conn.execute("ALTER SCHEMA sim RENAME TO saved_sim")
        conn.execute("CREATE SCHEMA sim")
        conn.execute(sql.SQL(Path("migrations/005_sim.sql").read_text()))
        conn.execute(
            "DELETE FROM public.schema_migrations WHERE name = '006_stock_by_size.sql'"
        )
        for size in sizes:
            conn.execute(
                "INSERT INTO sim.sizes (asin, size, generator_version, seed) "
                "VALUES ('old', %s, 'v1', 7)",
                (size,),
            )
        conn.execute(
            "INSERT INTO sim.stock (asin, quantity, generator_version, seed) "
            "VALUES ('old', 4, 'v1', 7)"
        )
        if len(sizes) == 1:
            db.apply_sql(conn, Path("migrations"))
            assert conn.execute(
                "SELECT size, quantity, generator_version, seed FROM sim.stock"
            ).fetchone() == ("S", 4, "v1", 7)
        else:
            with pytest.raises(psycopg.errors.RaiseException, match="exactly one"):
                db.apply_sql(conn, Path("migrations"))
            assert conn.execute("SELECT quantity FROM sim.stock").fetchone() == (4,)


def test_stock_by_size(migrated: dict[str, str]) -> None:
    with db.connect("sim", migrated) as conn:
        conn.execute("""
            INSERT INTO sim.sizes (asin, size, generator_version, seed)
            VALUES ('shirt', 'S', 'v1', 1), ('shirt', 'M', 'v1', 2),
                   ('other-shirt', 'L', 'v1', 3)
        """)
        insert = """
            INSERT INTO sim.stock (asin, size, quantity, generator_version, seed)
            VALUES ('shirt', %s, %s, 'v1', %s)
        """
        conn.execute(insert, ("S", 0, 1))
        conn.execute(insert, ("M", 5, 2))
        assert conn.execute(
            "SELECT size, quantity FROM sim.stock WHERE asin = 'shirt' ORDER BY size"
        ).fetchall() == [("M", 5), ("S", 0)]
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(insert, ("M", 9, 2))
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            conn.execute(insert, ("L", 1, 3))
        with pytest.raises(psycopg.errors.NotNullViolation):
            conn.execute(insert, (None, 1, 4))
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("UPDATE sim.stock SET quantity = -1 WHERE asin = 'shirt'")
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            conn.execute("DELETE FROM sim.sizes WHERE asin = 'shirt' AND size = 'S'")


def test_synthetic(migrated: dict[str, str]) -> None:

    with db.connect("sim", migrated) as conn:
        conn.execute(
            "INSERT INTO sim.sizes (asin,size,generator_version,seed) "
            "VALUES ('sample','one size','v1',0), ('other','one size','v1',0)"
        )
        conn.execute(
            "INSERT INTO sim.stock(asin,size,quantity,generator_version,seed) "
            "VALUES ('sample','one size',0,'v1',0)"
        )
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute(
                "INSERT INTO sim.stock(asin,size,quantity,generator_version,seed,synthetic) "
                "VALUES ('other','one size',1,'v1',0,false)"
            )
    for role in ("catalog", "cart", "harness", "enrichment", "audit", "memory"):
        with db.connect(role, migrated) as conn:
            if role in ("enrichment", "audit", "memory"):
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    conn.execute("SELECT * FROM sim.stock")
                for other in ("catalog", "cart", "harness", "sim"):
                    with pytest.raises(psycopg.errors.InsufficientPrivilege):
                        conn.execute(
                            sql.SQL("SET ROLE {}").format(sql.Identifier(other))
                        )
            else:
                assert conn.execute(
                    "SELECT quantity, synthetic FROM sim.stock WHERE asin = 'sample' AND size = 'one size'"
                ).fetchone() == (0, True)
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute("DELETE FROM sim.stock")


def test_memory(migrated: dict[str, str]) -> None:

    with db.memory_store(migrated) as store:
        for user in ("one", "two"):
            store.put((user,), "choice", {"owner": user})
        item = store.get(("one",), "choice")
        assert item and item.value == {"owner": "one"}
    with (
        db.connect("harness", migrated) as conn,
        pytest.raises(psycopg.errors.InsufficientPrivilege),
    ):
        conn.execute("SELECT * FROM memory.store")


@pytest.mark.parametrize("role", [*SCHEMAS, "enrichment", "audit"])
def test_existing_access(migrated: dict[str, str], role: str) -> None:
    """Check effective grants on every migrated table, including explicit grants."""

    with db.connect(role, migrated) as conn:
        rows = conn.execute(
            """
            SELECT n.nspname, c.relname,
                   has_table_privilege(c.oid, 'SELECT'),
                   has_table_privilege(c.oid, 'INSERT'),
                   has_table_privilege(c.oid, 'UPDATE'),
                   has_table_privilege(c.oid, 'DELETE'),
                   has_table_privilege(c.oid, 'TRUNCATE')
            FROM pg_class c JOIN pg_namespace n ON c.relnamespace = n.oid
            WHERE c.relkind = 'r' AND n.nspname = ANY(%s)
        """,
            (list(SCHEMAS),),
        ).fetchall()
        assert {r[0] for r in rows} == set(SCHEMAS)
        for schema, table, *rights in rows:
            writable = (role == schema and table != "store_migrations") or (
                schema == "catalog"
                and (role, table)
                in {("enrichment", "enrichments"), ("audit", "audits")}
            )
            readable = (
                writable
                or (schema == "sim" and role in ("catalog", "cart", "harness"))
                or (
                    role in ("enrichment", "audit")
                    and schema == "catalog"
                    and table in ("products", "product_facets")
                )
            )
            assert rights == [readable, writable, writable, writable, False], (
                role,
                schema,
                table,
            )


def test_rotate_password(migrated: dict[str, str]) -> None:

    updated = dict(migrated, CART_PASSWORD=secrets.token_hex())
    try:
        db.migrate(updated)
        with pytest.raises(psycopg.OperationalError, match="password"):
            db.connect("cart", migrated)
        with db.connect("cart", updated) as conn:
            conn.execute("SELECT * FROM cart.carts")
    finally:
        db.migrate(migrated)


def test_cart_item_sizes(migrated: dict[str, str]) -> None:
    # Deliberately use products with no simulation rows.
    with db.connect("cart", migrated) as conn:
        carts = conn.execute(
            "INSERT INTO cart.carts(user_id) VALUES (gen_random_uuid()), (gen_random_uuid()) RETURNING id"
        ).fetchall()
        first, second = (row[0] for row in carts)
        insert = "INSERT INTO cart.cart_items(cart_id, asin, size, quantity) VALUES (%s, %s, %s, %s)"
        conn.execute(insert, (first, "tee", "S", 1))
        conn.execute(insert, (first, "tee", "M", 2))
        conn.execute(insert, (first, "coat", "S", 3))
        conn.execute(insert, (second, "tee", "S", 4))
        conn.execute(insert, (first, "scarf", "one size", 1))
        assert conn.execute(
            "SELECT asin, size, quantity FROM cart.cart_items WHERE cart_id = %s ORDER BY asin, size",
            (first,),
        ).fetchall() == [
            ("coat", "S", 3),
            ("scarf", "one size", 1),
            ("tee", "M", 2),
            ("tee", "S", 1),
        ]
        with pytest.raises(psycopg.errors.UniqueViolation):
            conn.execute(insert, (first, "tee", "S", 9))
        with pytest.raises(psycopg.errors.NotNullViolation):
            conn.execute(insert, (second, "coat", None, 1))


@pytest.mark.parametrize(
    "table, fields, values",
    [
        ("cart_items", "quantity", "1"),
        ("decisions", "decision, trust_score", "'keep', 1"),
    ],
)
def test_cart_requires_size(
    migrated: dict[str, str], table: str, fields: str, values: str
) -> None:
    with db.connect("cart", migrated) as conn:
        conn.execute("INSERT INTO cart.carts(user_id) VALUES (gen_random_uuid())")
        with pytest.raises(psycopg.errors.NotNullViolation) as exc:
            conn.execute(
                sql.SQL(
                    "INSERT INTO cart.{} (cart_id, asin, {}) SELECT id, 'unsized', {} FROM cart.carts LIMIT 1"
                ).format(sql.Identifier(table), sql.SQL(fields), sql.SQL(values))
            )
        assert exc.value.diag.column_name == "size"


def test_decision_and_event_sizes(migrated: dict[str, str]) -> None:
    with db.connect("cart", migrated) as conn:
        assert conn.execute("""
            WITH new_cart AS (INSERT INTO cart.carts(user_id) VALUES (gen_random_uuid()) RETURNING id)
            INSERT INTO cart.decisions(cart_id, asin, size, decision, trust_score)
            SELECT id, 'hat', 'one size', 'keep', 1 FROM new_cart
            RETURNING size
        """).fetchone() == ("one size",)
    with db.connect("sim", migrated) as conn:
        for size in (None, "M"):
            assert conn.execute(
                "INSERT INTO sim.events(asin, size, event, generator_version, seed) "
                "VALUES ('tee', %s, '{}', 'v1', 0) RETURNING size",
                (size,),
            ).fetchone() == (size,)


@pytest.mark.parametrize("sizes", [[], ["one size"], ["S", "M"]])
def test_cart_size_upgrade(migrated: dict[str, str], sizes: list[str]) -> None:
    with (
        db.connect("postgres", migrated) as conn,
        conn.transaction(force_rollback=True),
    ):
        conn.execute("ALTER SCHEMA cart RENAME TO saved_cart")
        conn.execute("CREATE SCHEMA cart")
        conn.execute(sql.SQL(Path("migrations/003_cart.sql").read_text()))
        conn.execute("ALTER TABLE sim.events DROP COLUMN IF EXISTS size")
        conn.execute(
            "DELETE FROM public.schema_migrations WHERE name = '007_cart_sizes.sql'"
        )
        for size in sizes:
            conn.execute(
                "INSERT INTO sim.sizes (asin, size, generator_version, seed) VALUES ('legacy', %s, 'v1', 0)",
                (size,),
            )
        conn.execute("INSERT INTO cart.carts(user_id) VALUES (gen_random_uuid())")
        conn.execute(
            "INSERT INTO cart.cart_items SELECT id, 'legacy', 2 FROM cart.carts"
        )
        conn.execute(
            "INSERT INTO cart.decisions(cart_id, asin, decision, trust_score) SELECT id, 'legacy', 'keep', 1 FROM cart.carts"
        )
        if len(sizes) == 1:
            db.apply_sql(conn, Path("migrations"))
            assert conn.execute(
                "SELECT size, quantity FROM cart.cart_items"
            ).fetchone() == ("one size", 2)
            assert conn.execute(
                "SELECT size, decision FROM cart.decisions"
            ).fetchone() == ("one size", "keep")
        else:
            with pytest.raises(psycopg.errors.RaiseException, match="exactly one"):
                db.apply_sql(conn, Path("migrations"))
            assert conn.execute("SELECT quantity FROM cart.cart_items").fetchone() == (
                2,
            )
