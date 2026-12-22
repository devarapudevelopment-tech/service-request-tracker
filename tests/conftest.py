"""Build a small, disposable 311 snapshot for HTTP tests."""

import os

import pytest
from fastapi.testclient import TestClient

from api import main


@pytest.fixture(scope="session")
def client():
    if main.ENV != "test" or os.environ.get("PGDATABASE") != "tracker_test":
        pytest.fail("Run ./test.sh to create an isolated database")
    with main.connect() as db:
        db.execute("""
            CREATE TABLE requests (
              id text PRIMARY KEY, created_at timestamp NOT NULL, closed_at timestamp,
              agency text NOT NULL, issue text NOT NULL, status text NOT NULL, borough text NOT NULL
            )
        """)
        # Two records share a timestamp to exercise the pagination tie-break.
        db.execute("""
            INSERT INTO requests VALUES
              ('101', '2026-01-01 08:00', NULL, 'DOT', 'Pothole', 'Open', 'QUEENS'),
              ('102', '2026-01-02 09:00', '2026-01-03', 'DOT', 'Street light', 'Closed', 'BRONX'),
              ('103', '2026-01-02 09:00', NULL, 'DEP', 'Water leak', 'Open', 'BROOKLYN')
        """)
    with TestClient(main.app) as http:
        yield http
