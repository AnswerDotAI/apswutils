from apswutils.db import NotFoundError, PrimaryKeyRequired
import pytest
import apsw


def test_upsert(fresh_db):
    table = fresh_db["table"]
    table.insert({"id": 1, "name": "Cleo"}, pk="id")
    table.upsert({"id": 1, "age": 5}, pk="id", alter=True)
    # Check the returned value
    assert table.result == [{"id": 1, "name": "Cleo", "age": 5}]
    # Check the database itself
    assert list(table.rows) == [{"id": 1, "name": "Cleo", "age": 5}]
    assert table.last_pk == 1
    from apsw import ConstraintError
    table.create_index(["name"], unique=True)
    with pytest.raises(ConstraintError): fresh_db.table("table", replace=True).upsert({"id": 2, "name": "Cleo"}, pk="id")
    assert table.count == 1 and table.get(1)["name"] == "Cleo"


def test_upsert_implicit_rowid(fresh_db):
    table = fresh_db["dogs"].insert({"name": "Cleo"})
    table.upsert({"rowid": table.last_pk, "name": "Nixie"}, pk=table.pks)
    assert table.result == list(table.rows) == [{"name": "Nixie"}]
    table.upsert({"rowid": 2, "name": "Cleo"}, pk=table.pks)
    assert table.result == [{"name": "Cleo"}]


@pytest.mark.parametrize("batch_size", [1, 2])
def test_upsert_all(fresh_db, batch_size):
    table = fresh_db["table"]
    table.upsert_all([{"id": 1, "name": "Cleo"}, {"id": 2, "name": "Nixie"}], pk="id", batch_size=batch_size)
    assert table.last_pk is None
    table.upsert_all([{"id": 1, "age": 4}, {"id": 2, "age": 5}], pk="id", alter=True)
    assert table.result == list(table.rows) == [{"id": 1, "name": "Cleo", "age": 4}, {"id": 2, "name": "Nixie", "age": 5}]
    table.upsert_all([{"id": 1, "age": 6}, {"id": 2, "name": "Pixie"}], pk="id", batch_size=batch_size)
    assert table.result == list(table.rows) == [{"id": 1, "name": "Cleo", "age": 6}, {"id": 2, "name": "Pixie", "age": 5}]
    assert table.last_pk is None


def test_upsert_all_single_column(fresh_db):
    table = fresh_db["table"]
    result = table.upsert_all([{"name": "Cleo"}], pk="name").result
    # Check the returned value
    assert result == [{"name": "Cleo"}]
    # Check the database itself
    assert list(table.rows) == [{"name": "Cleo"}]
    assert table.pks == ["name"]
    assert table.last_pk == "Cleo"


def test_upsert_all_not_null(fresh_db):
    # https://github.com/simonw/sqlite-utils/issues/538
    fresh_db["comments"].upsert_all(
        [{"id": 1, "name": "Cleo"}],
        pk="id",
        not_null=["name"],
    )
    # Check the returned value
    assert fresh_db["comments"].result == [{"id": 1, "name": "Cleo"}]
    # Check the database itself
    assert list(fresh_db["comments"].rows) == [{"id": 1, "name": "Cleo"}]
    table = fresh_db["comments"]
    table.upsert({"id": 2, "name": "Nixie"}, pk="id")
    assert table.result == [{"id": 2, "name": "Nixie"}]
    table.upsert({"id": 2, "age": 5}, pk="id", alter=True)
    assert table.result == [{"id": 2, "name": "Nixie", "age": 5}]
    with pytest.raises(NotFoundError): table.upsert({"id": 3, "age": 5}, pk="id")

    tasks = fresh_db["tasks"].insert(dict(id=1, owner="Alice", title="Plan", done=0), pk="id", not_null=["title"])
    def finish(owner): tasks.insert_all([dict(id=1, owner=owner, done=1)], pk="id", upsert=True, upsert_scope=iter(["owner"]))
    with pytest.raises(NotFoundError): finish("Bob")
    finish("Alice")
    assert tasks.result == [dict(id=1, owner="Alice", title="Plan", done=1)]

    fresh_db.conn.limit(apsw.SQLITE_LIMIT_VARIABLE_NUMBER, 3)
    rows = [dict(id=i, owner="Bob", title="Edit") for i in (1, 2)]
    with pytest.raises(NotFoundError):
        tasks.insert_chunk(alter=False, extracts={}, chunk=rows, all_columns=list(rows[0]), hash_id=None, hash_id_columns=None,
                           upsert=True, pk="id", conversions={}, replace=False, ignore=False, upsert_scope=iter(["owner"]))
    assert tasks.get(1)["owner"] == "Alice"


def test_upsert_error_if_no_pk(fresh_db):
    table = fresh_db["table"]
    with pytest.raises(PrimaryKeyRequired):
        table.upsert_all([{"id": 1, "name": "Cleo"}])
    with pytest.raises(PrimaryKeyRequired):
        table.upsert({"id": 1, "name": "Cleo"})


def test_upsert_with_hash_id(fresh_db):
    table = fresh_db["table"]
    table.upsert({"foo": "bar"}, hash_id="pk")
    # Check the returned value
    assert [{"pk": "a5e744d0164540d33b1d7ea616c28f2fa97e754a", "foo": "bar"}] == list(
        table.result
    )
    # Check the database itself
    assert [{"pk": "a5e744d0164540d33b1d7ea616c28f2fa97e754a", "foo": "bar"}] == list(
        table.rows
    )
    assert "a5e744d0164540d33b1d7ea616c28f2fa97e754a" == table.last_pk


@pytest.mark.parametrize("hash_id", (None, "custom_id"))
def test_upsert_with_hash_id_columns(fresh_db, hash_id):
    table = fresh_db["table"]
    key = hash_id or "id"
    row = dict(a=1, b=2, c=3)
    table.upsert(row, hash_id=hash_id, hash_id_columns=("a", "b"))
    assert table.last_pk == "4acc71e0547112eb432f0a36fb1924c4a738cb49"
    expected = {key: table.last_pk, **row}
    assert table.result == list(table.rows) == [expected]

    table.upsert_all([row, dict(row, c=4)], hash_id=hash_id, hash_id_columns=iter(("a", "b")), batch_size=1)
    assert table.result == list(table.rows) == [dict(expected, c=4)]
    batch = dict(extracts={}, chunk=[row, dict(row, c=5)], all_columns=[key, *row], hash_id=key,
                 upsert=True, pk=key, conversions={}, replace=False, ignore=False)
    fresh_db.conn.limit(apsw.SQLITE_LIMIT_VARIABLE_NUMBER, 4)
    queries = table.build_insert_queries_and_params(hash_id_columns=iter(("a", "b")), **batch)
    assert [r for q in queries for r in fresh_db.execute_returning_dicts(*q)] == [expected, dict(expected, c=5)]
    assert table.insert_chunk(alter=False, hash_id_columns=iter(("a", "b")), **batch) == [expected, dict(expected, c=5)]


def test_upsert_compound_primary_key(fresh_db):
    table = fresh_db["table"]
    table.upsert_all(
        [
            {"species": "dog", "id": 1, "name": "Cleo", "age": 4},
            {"species": "cat", "id": 1, "name": "Catbag"},
        ],
        pk=("species", "id"),
    )
    assert table.last_pk is None
    table.upsert({"species": "dog", "id": 1, "age": 5}, pk=("species", "id"))
    assert ("dog", 1) == table.last_pk
    # Check the returned value
    # Only one record was changed, so we don't look at all the rows
    assert [
        {"species": "dog", "id": 1, "name": "Cleo", "age": 5},
    ] == table.result
    # Check the database itself, the `.row` propery returns all rows
    assert [
        {"species": "dog", "id": 1, "name": "Cleo", "age": 5},
        {"species": "cat", "id": 1, "name": "Catbag", "age": None},
    ] == list(table.rows)
    # .upsert_all() with a single item should set .last_pk
    table.upsert_all([{"species": "cat", "id": 1, "age": 5}], pk=("species", "id"))
    assert ("cat", 1) == table.last_pk
