# ADR 0002: PostgreSQL + PostGIS (SQL, not NoSQL)

- **Status:** Accepted
- **Date:** 2026-11-28

## Context
The core rule is that two people can never be promised the same food. Requests, listings, ratings and reports are highly relational. "Nearest first" should use real distances.

## Decision
Keep **PostgreSQL** and add **PostGIS** (`postgis/postgis:18-3.6`), used through GeoDjango. Stock changes run in transactions with `SELECT ... FOR UPDATE` and a CHECK constraint.

## Alternatives considered
- **MongoDB**: good for document aggregates (used in ConferenceHub), weaker for multi-row invariants and relational reporting here.
- **PostgreSQL without PostGIS**: distances by hand-written formulas, no spatial index.

## Consequences
- ACID guarantees and spatial indexes (GiST).
- GDAL/GEOS are needed, so the app runs in Docker rather than directly on Windows.
- District boundaries come from geoBoundaries (ODbL 1.0): attribution required.
