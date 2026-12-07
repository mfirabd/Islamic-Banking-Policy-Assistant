import pytest

from app.chunking import split_text

WORDS = [f"word{i}" for i in range(300)]
TEXT = " ".join(WORDS)


def test_short_text_stays_whole():
    assert split_text("One short\n paragraph.", 100, 20) == ["One short paragraph."]


def test_empty_page_gives_no_chunks():
    assert split_text("  \n ", 100, 20) == []


def test_chunks_respect_size_and_never_cut_words():
    for piece in split_text(TEXT, 200, 40):
        assert len(piece) <= 200
        assert set(piece.split()) <= set(WORDS)


def test_no_word_is_lost():
    found = {w for piece in split_text(TEXT, 200, 40) for w in piece.split()}
    assert found == set(WORDS)


def test_neighbouring_chunks_overlap():
    pieces = split_text(TEXT, 200, 40)
    for left, right in zip(pieces, pieces[1:]):
        assert right.split()[0] in left.split()


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        split_text(TEXT, 100, 100)
