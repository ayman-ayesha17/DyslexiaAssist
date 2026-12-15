from security import (
    generate_session_id,
    hash_text,
    is_safe_path,
    validate_text,
)


def test_hash_text():
    result = hash_text("hello")

    assert isinstance(result, str)
    assert len(result) == 64
    assert result == hash_text("hello")


def test_generate_session_id():
    first = generate_session_id()
    second = generate_session_id()

    assert isinstance(first, str)
    assert len(first) == 32
    assert first != second


def test_safe_path(tmp_path):
    safe_file = tmp_path / "session.json"

    assert is_safe_path(safe_file, tmp_path)


def test_unsafe_path(tmp_path):
    outside_file = tmp_path.parent / "outside.txt"

    assert not is_safe_path(outside_file, tmp_path)


def test_validate_text():
    assert validate_text("Hello world")
    assert not validate_text("x" * 10001)
    assert not validate_text(123)