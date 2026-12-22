"""Verify that an operator can match an API response to one safe log event."""

import json
import logging
from uuid import UUID

import pytest

from api import main


@pytest.fixture
def request_log(tmp_path, monkeypatch):
    logger = logging.getLogger("test.tracker.requests")
    logger.setLevel(logging.INFO)
    main.enable_file_logging(logger, str(tmp_path))
    monkeypatch.setattr(main, "log", logger)
    try:
        yield tmp_path / "requests.jsonl"
    finally:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()


@pytest.mark.parametrize(("number", "status"), [("101", 200), ("999", 404)])
def test_match_response_to_one_log_event(client, request_log, number, status):
    response = client.get(f"/api/requests/{number}", params={"note": "omit-this-value"})
    assert response.status_code == status
    raw = request_log.read_text()
    event = json.loads(raw)
    assert event["status"] == status
    assert UUID(event["request_id"]).version == 4
    assert event["request_id"] == response.headers["X-Request-ID"]
    assert event["environment"] == response.headers["X-Environment"] == "test"
    assert event["version"] == response.headers["X-Release"] == "ci"
    assert event["path"] == "/api/requests/{request_id}"
    assert f"/api/requests/{number}" not in raw
    assert "omit-this-value" not in raw


def test_health_probes_and_static_assets_stay_out_of_log(client, request_log):
    for path in ("/health", "/static/index.html"):
        assert client.get(path).status_code == 200
    assert request_log.read_text() == ""


def test_repeated_requests_have_distinct_ids(client, request_log):
    ids = [client.get("/api/summary").headers["X-Request-ID"] for _ in range(2)]
    assert ids[0] != ids[1]
    events = [json.loads(line) for line in request_log.read_text().splitlines()]
    assert [event["request_id"] for event in events] == ids
