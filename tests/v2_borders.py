"""v2's hand-written border table (backend/app/constants.py at tag v2-final) and the corrections found in Phase 0.
PostGIS-derived neighbours must match."""

BORDERS = {
    "Colombo": ["Gampaha", "Kalutara", "Kegalle", "Ratnapura"],
    "Gampaha": ["Kegalle", "Kurunegala", "Puttalam"],
    "Kalutara": ["Galle", "Ratnapura"],
    "Kandy": ["Matale", "Nuwara Eliya", "Kegalle", "Kurunegala"],
    "Matale": ["Kurunegala", "Anuradhapura", "Polonnaruwa", "Nuwara Eliya"],
    "Nuwara Eliya": ["Kegalle", "Ratnapura", "Badulla"],
    "Galle": ["Matara", "Ratnapura"],
    "Matara": ["Ratnapura", "Hambantota"],
    "Hambantota": ["Ratnapura", "Monaragala", "Badulla"],
    "Jaffna": ["Kilinochchi", "Mullaitivu"],
    "Kilinochchi": ["Mullaitivu", "Mannar"],
    "Mannar": ["Vavuniya", "Puttalam", "Anuradhapura"],
    "Vavuniya": ["Mullaitivu", "Anuradhapura", "Trincomalee"],
    "Mullaitivu": ["Trincomalee"],
    "Batticaloa": ["Polonnaruwa", "Ampara", "Trincomalee"],
    "Ampara": ["Monaragala", "Badulla", "Polonnaruwa"],
    "Trincomalee": ["Anuradhapura", "Polonnaruwa"],
    "Kurunegala": ["Puttalam", "Anuradhapura", "Kegalle"],
    "Puttalam": ["Anuradhapura"],
    "Anuradhapura": ["Polonnaruwa"],
    "Polonnaruwa": ["Badulla"],
    "Badulla": ["Ratnapura", "Monaragala"],
    "Monaragala": ["Ratnapura"],
    "Ratnapura": ["Kegalle"],
}


def pairs() -> set[frozenset[str]]:
    return {frozenset((a, b)) for a, bs in BORDERS.items() for b in bs}


# Checked against the full-detail geoBoundaries data (2026-11-28): v2's table was wrong on 8 pairs.
NOT_NEIGHBOURS = {  # v2 said neighbours; the districts are 8-14 km apart
    frozenset(("Badulla", "Hambantota")),  # 13.6 km gap (Monaragala lies between)
    frozenset(("Badulla", "Polonnaruwa")),  # 8.5 km gap
    frozenset(("Matale", "Nuwara Eliya")),  # 13.9 km gap (Kandy lies between)
}
MISSED_NEIGHBOURS = {  # real shared borders that v2 left out
    frozenset(("Ampara", "Hambantota")),  # 15.3 km
    frozenset(("Ampara", "Matale")),  # 11.6 km
    frozenset(("Badulla", "Kandy")),  # 40.5 km
    frozenset(("Badulla", "Matale")),  # 15.4 km
    frozenset(("Mannar", "Mullaitivu")),  # 55.4 km
}


def corrected_pairs() -> set[frozenset[str]]:
    return (pairs() - NOT_NEIGHBOURS) | MISSED_NEIGHBOURS
