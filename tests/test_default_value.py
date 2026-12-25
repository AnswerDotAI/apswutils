def test_expression_defaults(fresh_db):
    fresh_db.execute("CREATE TABLE words (n INTEGER DEFAULT 1, word TEXT DEFAULT ('abra' || 'cadabra'))")
    words = fresh_db["words"]
    assert words.insert(words.default_values).result == [dict(n=1, word="abracadabra")]
