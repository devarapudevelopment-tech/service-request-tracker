# Service Request Tracker

[![Tracker CI](https://github.com/devarapudevelopment-tech/service-request-tracker/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/devarapudevelopment-tech/service-request-tracker/actions/workflows/ci.yml)
[![Quality gate](https://sonarcloud.io/api/project_badges/measure?project=devarapudevelopment-tech_service-request-tracker&metric=alert_status)](https://sonarcloud.io/dashboard?id=devarapudevelopment-tech_service-request-tracker)

A small FastAPI service for filtering [NYC 311 requests](https://data.cityofnewyork.us/d/erm2-nwe9) by agency, status and request ID. Each response includes a request ID, environment and release so you can find the matching log event.

## Run the tests

Install Python 3.12 and start Docker. From the repository root, run

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
./test.sh
```

The script starts a PostgreSQL 16 container on a random loopback port. It uses three fictional requests, writes JUnit and coverage reports and stops the temporary database on exit. It needs no lab credentials. To run a single test, use `./test.sh -k stable_paging`.

## Check a change

1. Open a pull request targeting `main`. **Python tests** runs pytest with an 85% minimum for line and branch coverage combined.
2. Open the Actions run to download **test-evidence**. It contains `test-results.xml` and `coverage.xml` for 14 days.
3. **SonarQube quality gate** imports the reports, analyzes the API and waits for a pass or failure. Inspect the [SonarQube project](https://sonarcloud.io/dashboard?id=devarapudevelopment-tech_service-request-tracker) for findings.
4. Review the diff before merging. The checks run again on `main`.

Only the scan job requests a short-lived identity through GitHub OIDC. Pull requests from forks and Dependabot run tests only. The workflow has no deployment access. Local release promotion, Splunk and the dev and prod databases stay separate from CI.
