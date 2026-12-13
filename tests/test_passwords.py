from sql_viewer.security.passwords import hash_password, is_hashed, verify_password


def test_hash_roundtrip():
    stored = hash_password("s3cret", iterations=1000)
    assert is_hashed(stored)
    assert verify_password("s3cret", stored)
    assert not verify_password("wrong", stored)


def test_same_password_gets_different_salt():
    assert hash_password("x", iterations=1000) != hash_password("x", iterations=1000)


def test_garbage_is_rejected():
    assert not verify_password("x", "not-a-hash")
