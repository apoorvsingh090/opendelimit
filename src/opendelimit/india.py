"""All-India state registry for the SHRUG research ingest path.

This is an engineering registry, not an authoritative boundary or legal source.
It records the Census 2011 state codes used by SHRUG identifiers, an approximate
envelope for efficient spatial reads, and explicit UNRESOLVED entries where 2011
codes cannot be mapped to the 2026 seat table. An UNRESOLVED state is never
silently assigned a code or a seat target.
"""

from __future__ import annotations

from dataclasses import dataclass

BBox = tuple[float, float, float, float]  # lon_min, lat_min, lon_max, lat_max


@dataclass(frozen=True)
class State:
    """One 2011-coded state/UT that SHRUG can filter on."""

    name: str
    code: str
    slug: str
    bbox: BBox
    central_longitude: float
    sensitive: bool = False
    note: str = ""


@dataclass(frozen=True)
class Unresolved:
    """A seat-table entry with no unambiguous 2011 SHRUG code."""

    name: str
    reason: str


STATES: tuple[State, ...] = (
    State(
        "Jammu & Kashmir",
        "01",
        "jammu_and_kashmir",
        (73.0, 32.0, 80.5, 37.5),
        77.0,
        True,
        "2011 code 01 also contains present-day Ladakh; sensitive depiction",
    ),
    State("Himachal Pradesh", "02", "himachal_pradesh", (75.0, 30.4, 79.0, 33.2), 77.0),
    State("Punjab", "03", "punjab", (73.8, 29.9, 76.9, 32.6), 75.5),
    State("Chandigarh", "04", "chandigarh", (76.7, 30.6, 76.9, 30.8), 76.8),
    State("Uttarakhand", "05", "uttarakhand", (77.5, 28.7, 80.6, 31.4), 79.0),
    State("Haryana", "06", "haryana", (73.9, 27.4, 77.4, 30.9), 76.0),
    State("NCT of Delhi", "07", "delhi", (76.7, 28.4, 77.3, 28.9), 77.0),
    State("Rajasthan", "08", "rajasthan", (69.4, 23.0, 76.6, 30.5), 73.0),
    State("Uttar Pradesh", "09", "uttar_pradesh", (77.0, 23.1, 84.4, 30.4), 80.5),
    State("Bihar", "10", "bihar", (82.5, 24.4, 88.3, 27.5), 85.5),
    State("Sikkim", "11", "sikkim", (88.0, 27.0, 88.9, 28.1), 88.5),
    State(
        "Arunachal Pradesh",
        "12",
        "arunachal_pradesh",
        (91.5, 26.0, 97.5, 29.5),
        94.5,
        True,
        "Sensitive depiction; legal-spec section 7 human-review gate",
    ),
    State("Nagaland", "13", "nagaland", (93.0, 25.0, 95.5, 27.2), 94.2),
    State("Manipur", "14", "manipur", (92.8, 23.7, 94.8, 25.7), 93.8),
    State("Mizoram", "15", "mizoram", (92.0, 21.9, 93.6, 24.6), 92.8),
    State("Tripura", "16", "tripura", (90.9, 22.9, 92.3, 24.3), 91.6),
    State("Meghalaya", "17", "meghalaya", (89.0, 25.0, 92.5, 26.3), 90.8),
    State("Assam", "18", "assam", (89.5, 24.5, 96.0, 28.2), 92.8),
    State("West Bengal", "19", "west_bengal", (85.8, 21.5, 89.0, 27.2), 87.5),
    State("Jharkhand", "20", "jharkhand", (83.5, 21.9, 87.7, 25.1), 85.5),
    State("Odisha", "21", "odisha", (81.8, 17.8, 87.4, 22.5), 84.5),
    State("Chhattisgarh", "22", "chhattisgarh", (79.8, 17.6, 84.8, 24.1), 82.3),
    State("Madhya Pradesh", "23", "madhya_pradesh", (74.6, 21.0, 82.8, 26.9), 78.5),
    State("Gujarat", "24", "gujarat", (68.1, 20.1, 74.5, 24.7), 71.5),
    State("Daman & Diu", "25", "daman_and_diu", (72.5, 20.0, 73.0, 20.8), 72.7),
    State("Dadra & Nagar Haveli", "26", "dadra_and_nagar_haveli", (72.9, 20.0, 73.4, 20.5), 73.1),
    State("Maharashtra", "27", "maharashtra", (72.6, 15.7, 80.9, 21.8), 77.5),
    State(
        "Andhra Pradesh",
        "28",
        "andhra_pradesh",
        (76.6, 12.6, 84.0, 19.3),
        80.0,
        False,
        "2011 code 28 covers the undivided state, including present-day Telangana",
    ),
    State("Karnataka", "29", "karnataka", (74.0, 11.5, 78.6, 18.5), 76.5),
    State("Goa", "30", "goa", (72.5, 14.8, 74.3, 15.8), 73.4),
    State(
        "Lakshadweep",
        "31",
        "lakshadweep",
        (71.6, 10.5, 74.0, 12.5),
        72.6,
        False,
        "Island union territory; no automatic ferry adjacency",
    ),
    State("Kerala", "32", "kerala", (74.8, 8.1, 77.8, 12.0), 76.3),
    State("Tamil Nadu", "33", "tamil_nadu", (76.0, 8.0, 80.3, 13.1), 78.2),
    State(
        "Puducherry",
        "34",
        "puducherry",
        (79.5, 11.7, 79.9, 12.0),
        79.7,
        False,
        "Four non-contiguous districts; bbox covers only the main enclave",
    ),
    State(
        "Andaman & Nicobar Islands",
        "35",
        "andaman_and_nicobar",
        (92.0, 6.7, 94.5, 13.7),
        93.0,
        False,
        "Island union territory; no automatic ferry adjacency",
    ),
)

UNRESOLVED: tuple[Unresolved, ...] = (
    Unresolved(
        "Telangana", "No separate Census 2011 state code; 2011 SHRUG rows sit under code 28"
    ),
    Unresolved("Ladakh", "Part of 2011 code 01; no separate 2011 SHRUG state code"),
    Unresolved(
        "Dadra & Nagar Haveli and Daman & Diu",
        "2011 SHRUG has separate codes 25 and 26; the 2026 seat table combines them",
    ),
)

BY_CODE = {state.code: state for state in STATES}
BY_NAME = {state.name: state for state in STATES}
BY_NAME.update(
    {
        "Delhi": BY_CODE["07"],
        "Andaman & Nicobar Islands": BY_CODE["35"],
        "NCT of Delhi": BY_CODE["07"],
    }
)


def seat_table_name(state: State) -> str:
    """Return the name used in configs/india_2026_draft.json for this state."""
    if state.code == "07":
        return "NCT of Delhi"
    if state.code == "35":
        return "Andaman & Nicobar Islands"
    return state.name


def utm_zone(longitude: float) -> int:
    """Return the UTM zone for a longitude (-180..180)."""
    return int((longitude + 180) // 6) + 1


def metric_crs(state: State) -> str:
    """Return the northern-hemisphere UTM CRS for a state's central longitude."""
    return f"EPSG:326{utm_zone(state.central_longitude):02d}"


def require_resolvable(name: str) -> State:
    """Fail closed for a seat-table name that has no unambiguous 2011 code."""
    state = BY_NAME.get(name)
    if state is None:
        raise ValueError(f"No unambiguous 2011 SHRUG state code for {name!r}")
    return state
