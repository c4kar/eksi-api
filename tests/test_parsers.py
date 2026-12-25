from pathlib import Path

import pytest

from eksi_api import EksiSozlukClient

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def client() -> EksiSozlukClient:
    return EksiSozlukClient()


def read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_index_page_topics_and_pager(client):
    result = client._parse_index_page(read("index.html"), page=1)

    assert result["current_page"] == 2
    assert result["total_pages"] == 7
    topics = result["topics"]
    assert [t.slug for t in topics] == [
        "ornek-baslik--101",
        "baska-baslik--202",
        "sayisiz-baslik--303",
    ]
    assert [t.title for t in topics] == ["ornek baslik", "baska baslik", "sayisiz baslik"]
    assert [t.entry_count for t in topics] == [12, 3, 0]
    assert [t.topic_id for t in topics] == [101, 202, 303]


def test_index_page_skips_sponsored_slot(client):
    topics = client._parse_index_page(read("index.html"), page=1)["topics"]
    assert all("reklam" not in t.slug for t in topics)


def test_index_page_without_pager_falls_back_to_requested_page(client):
    result = client._parse_index_page("<ul class='topic-list partial'></ul>", page=4)
    assert result == {"topics": [], "current_page": 4, "total_pages": 4}


def test_topic_page_metadata_and_pager(client):
    result = client._parse_topic_page(read("topic.html"))

    assert result["topic_id"] == 101
    assert result["topic_title"] == "ornek baslik"
    assert result["topic_slug"] == "ornek-baslik"
    assert result["current_page"] == 1
    assert result["total_pages"] == 9


def test_topic_page_entries_and_malformed_entry_skipped(client):
    entries = client._parse_topic_page(read("topic.html"))["entries"]

    assert [e.entry_id for e in entries] == [1, 2]
    first = entries[0]
    assert first.author == "yazar1"
    assert first.author_id == 11
    assert first.content == "birinci entry"
    assert first.date == "01.01.2000 10:00"
    assert first.favorite_count == 5
    assert first.like_count == 2
    assert first.permalink == "/entry/1"


def test_empty_page_does_not_crash(client):
    result = client._parse_topic_page("<html></html>")
    assert result["entries"] == []
    assert result["topic_id"] == 0
    assert result["total_pages"] == 1
