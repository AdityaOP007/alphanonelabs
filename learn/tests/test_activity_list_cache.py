"""The stored activity list: few rows read, and never out of date.

These tests run the real SQL on SQLite, built from the real migrations.
"""

import base64
import json

import pytest

from tests.helpers import MockRequest, SqliteDB, load_worker, make_env

worker = load_worker()


def _enc(val):
    return "v1:" + base64.b64encode(b"\x00" * 12 + val.encode("utf-8")).decode("ascii")


@pytest.fixture
def db():
    db = SqliteDB()
    for uid in ("host-1", "user-1"):
        db.insert("users", id=uid, username_hash=uid, email_hash=uid, name=_enc(uid), username=_enc(uid),
                  email=_enc(uid), password_hash="", role=_enc("member"))
    db.insert("activities", id="act-1", title="Python", host_id="host-1", slug="python", description="plain:Hi",
              type="course")
    db.insert("activities", id="act-2", title="Art", host_id="host-1", slug="art", description="", type="course")
    db.insert("sessions", id="ses-1", activity_id="act-1", title="Intro")
    db.insert("tags", id="t1", name="Code")
    db.insert("activity_tags", activity_id="act-1", tag_id="t1")
    return db


@pytest.fixture
def builds(monkeypatch):
    """Counts how often a list is built from all its rows."""
    made = []
    build = worker._build_activity_list_query
    monkeypatch.setattr(worker, "_build_activity_list_query", lambda **f: made.append(f) or build(**f))
    return made


async def _list(db, query="", **headers):
    req = MockRequest(url="http://localhost/api/activities" + query, headers=headers)
    return json.loads(await worker._activity_list_response_json(req, make_env(db=db)))["activities"]


async def test_second_visitor_gets_the_stored_list(db, builds):
    first = await _list(db)
    assert await _list(db) == first
    assert len(builds) == 1
    assert {a["host_name"] for a in first} == {"host-1"}


async def test_host_names_stay_encrypted_in_the_stored_list(db):
    await _list(db)
    (body,), = db.rows("SELECT body FROM activity_list_cache")
    assert "host-1" not in body
    assert "Hi" in body


@pytest.mark.parametrize("change", [
    "UPDATE activities SET title='New' WHERE id='act-1'",
    "UPDATE activities SET status='draft' WHERE id='act-1'",
    "DELETE FROM activities WHERE id='act-2'",
    "INSERT INTO activities (id,title,host_id,slug,description) VALUES ('act-3','C','host-1','c','')",
    "INSERT INTO activity_tags (activity_id,tag_id) VALUES ('act-2','t1')",
    "DELETE FROM activity_tags",
    "UPDATE tags SET name='Coding'",
    "INSERT INTO enrollments (id,activity_id,user_id) VALUES ('e1','act-1','user-1')",
    "INSERT INTO sessions (id,activity_id,title) VALUES ('ses-2','act-1','B')",
    "UPDATE sessions SET status='cancelled'",
    "DELETE FROM sessions",
    "INSERT INTO activity_interest (id,activity_id,user_id,status) VALUES ('i1','act-1','user-1','interested')",
    "UPDATE users SET name='" + _enc("Renamed") + "' WHERE id='host-1'",
])
async def test_every_change_shows_at_once(db, builds, change):
    before = await _list(db)
    db.con.execute(change)
    after = await _list(db)
    assert after != before
    assert len(builds) == 2
    assert await _list(db) == after
    assert len(builds) == 2


@pytest.mark.parametrize("table,change", [
    ("enrollments", "UPDATE enrollments SET status='cancelled'"), ("enrollments", "DELETE FROM enrollments"),
    ("activity_interest", "UPDATE activity_interest SET status='withdrawn'"),
    ("activity_interest", "DELETE FROM activity_interest"),
])
async def test_leaving_shows_at_once(db, table, change):
    status = "active" if table == "enrollments" else "interested"
    db.insert(table, id="x", activity_id="act-1", user_id="user-1", status=status)
    before = await _list(db)
    db.con.execute(change)
    assert await _list(db) != before


async def test_change_while_building_is_not_lost(db, monkeypatch):
    store = worker._store_activity_list

    async def late(*args):
        db.con.execute("UPDATE activities SET title='Newer' WHERE id='act-1'")
        await store(*args)

    monkeypatch.setattr(worker, "_store_activity_list", late)
    await _list(db)
    monkeypatch.setattr(worker, "_store_activity_list", store)
    assert "Newer" in {a["title"] for a in await _list(db)}


async def test_filters_are_stored_apart(db, builds):
    for _ in range(2):
        assert len(await _list(db)) == 2
        assert [a["id"] for a in await _list(db, "?tag=Code")] == ["act-1"]
        assert [a["id"] for a in await _list(db, "?q=art")] == ["act-2"]
    assert len(builds) == 2  # the search uses the full list


async def test_invented_filters_are_not_stored(db):
    assert await _list(db, "?type=zz") == []
    assert db.rows("SELECT key FROM activity_list_cache") == []


async def test_private_lists_are_never_stored(db):
    db.con.execute("UPDATE activities SET status='draft'")
    auth = "Bearer " + worker.create_token("host-1", "host-1", "member", "test-jwt-secret")
    assert len(await _list(db, "?status=draft", Authorization=auth)) == 2
    assert db.rows("SELECT key FROM activity_list_cache") == []


async def test_list_works_without_the_tables(db):
    db.con.executescript("DROP TABLE activity_list_cache; DROP TABLE activity_list_version;")
    assert len(await _list(db)) == 2


async def test_very_long_list_is_shown_but_not_stored(db, monkeypatch):
    monkeypatch.setattr(worker, "_STORED_LIST_MAX_CHARS", 10)
    assert len(await _list(db)) == 2
    assert db.rows("SELECT key FROM activity_list_cache") == []


async def test_init_db_makes_the_same_tables_and_triggers():
    query = "SELECT type,name FROM sqlite_master WHERE name LIKE 'trg_list_%' OR name LIKE 'activity_list_%' ORDER BY 1,2"
    migrated = SqliteDB().rows(query)
    db = SqliteDB()
    for kind, name in migrated:
        if kind == "trigger":
            db.con.execute(f"DROP TRIGGER {name}")
    db.con.executescript("DROP TABLE activity_list_cache; DROP TABLE activity_list_version;")
    await worker.init_db(make_env(db=db))
    assert db.rows(query) == migrated
    assert len(migrated) == 18
