import pytest

from api.main import should_log


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/health", False),
        ("/static/index.html", False),
        ("/api/requests", True),
        ("/missing", True),
    ],
)
def test_logging_policy(path, expected):
    assert should_log(path) is expected


def test_tracker_and_health(client):
    assert "NYC 311 requests" in client.get("/").text
    assert client.get("/health").json() == {"status": "ok", "environment": "test", "version": "ci"}


def test_summary_matches_the_snapshot(client):
    data = client.get("/api/summary").json()
    assert data["total"] == 3
    assert data["agency"] == ["DEP", "DOT"]
    assert data["status"] == ["Closed", "Open"]
    assert data["as_of"] == "2026-01-02T09:00:00"


def test_stable_paging_with_equal_timestamps(client):
    pages = [client.get("/api/requests", params={"page": n, "limit": 2}).json() for n in (1, 2, 3)]
    assert [p["total"] for p in pages] == [3, 3, 3]
    assert [[item["id"] for item in p["items"]] for p in pages] == [["103", "102"], ["101"], []]


@pytest.mark.parametrize(
    ("filters", "matches"),
    [
        ({"status": "Open", "agency": "DOT"}, ["101"]),
        ({"id": " 102 "}, ["102"]),
        ({"id": "102", "status": "Open"}, []),
        ({"agency": "O'Brien"}, []),
    ],
)
def test_search_uses_all_filters(client, filters, matches):
    data = client.get("/api/requests", params=filters).json()
    assert data["total"] == len(matches)
    assert [item["id"] for item in data["items"]] == matches


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "page=0", "page=bad"])
def test_invalid_paging_is_rejected(client, query):
    assert client.get("/api/requests?" + query).status_code == 422


def test_request_lookup(client):
    response = client.get("/api/requests/103")
    assert response.status_code == 200
    assert response.json()["issue"] == "Water leak"
    assert response.json()["closed_at"] is None
    assert client.get("/api/requests/999").status_code == 404
