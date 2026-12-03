"""Parse Census PCA tables without losing zero-padded location codes."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

CODE_WIDTHS = {
    "State": 2,
    "District": 3,
    "Sub District": 4,
    "Subdistt": 4,
    "CD Block": 4,
    "Town/Village": 6,
    "Ward": 4,
}
POPULATION_COLUMNS = ["TOT_P", "P_SC", "P_ST"]


def _normalise_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Unite the two PCA schemas used by the Goa source files."""
    frame = frame.rename(columns=str.strip)
    out = frame.rename(columns={"Subdistt": "Sub District"}).copy()
    missing = ({"State", "District", "Town/Village", "Ward"} | set(POPULATION_COLUMNS)) - set(
        out.columns
    )
    if missing:
        raise ValueError(f"PCA table is missing required columns: {sorted(missing)}")
    return out


def read_pca(path: str | Path) -> pd.DataFrame:
    """Read a PCA workbook as strings and normalise code widths."""
    frame = pd.read_excel(path, dtype=str)
    out = _normalise_columns(frame)
    for column, width in CODE_WIDTHS.items():
        if column == "Subdistt" or column not in out:
            continue
        values = out[column].astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
        out[column] = values.str.zfill(width)
    for column in POPULATION_COLUMNS:
        out[column] = pd.to_numeric(out[column], errors="raise").astype("int64")
    return out


def select_villages(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Select rural village leaf rows, rejecting duplicate atomic units."""
    selected = pd.concat([frame.loc[frame["Level"].eq("VILLAGE")].copy() for frame in frames])
    if selected.empty:
        raise ValueError("No VILLAGE rows found in PCA input")
    # North Goa PCA supplies CD-block codes, not Census sub-district codes.
    # State+district+village is the unambiguous atomic key; the source
    # sub-district dimension is retained separately where available.
    for column in POPULATION_COLUMNS:
        selected[column] = pd.to_numeric(selected[column], errors="raise").astype("int64")
    selected["unit_id"] = selected["State"] + selected["District"] + selected["Town/Village"]
    if "Sub District" not in selected:
        selected["Sub District"] = ""
    else:
        selected["Sub District"] = selected["Sub District"].fillna("")
    duplicates = selected.loc[selected["unit_id"].duplicated(keep=False), "unit_id"].unique()
    if len(duplicates):
        raise ValueError(f"Duplicate village keys in PCA: {duplicates[:10].tolist()}")
    columns = [
        "unit_id",
        "State",
        "District",
        "Sub District",
        "Town/Village",
        "Name",
        "TRU",
        *POPULATION_COLUMNS,
    ]
    return selected[columns].sort_values("unit_id").reset_index(drop=True)


def district_totals(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Extract district totals, or sum mutually exclusive CD-block Total rows.

    North Goa's supplied CD-block PCA has no DISTRICT/Total row. Its six CD
    Block/Total rows are mutually exclusive and sum to the district total. This
    fallback is explicit and tested; it is not inferred from village rows.
    """
    pieces = []
    for frame in frames:
        total = frame.loc[frame["Level"].eq("DISTRICT") & frame["TRU"].eq("Total")]
        if total.empty:
            total = frame.loc[frame["Level"].eq("CD BLOCK") & frame["TRU"].eq("Total")]
            # North Goa's seven outgrowth leaf rows sit outside the CD-block
            # totals; the two groups together equal the district total.
            outgrowths = frame.loc[frame["Level"].eq("OG")]
            total = pd.concat([total, outgrowths])
        if total.empty:
            raise ValueError("No district total or mutually exclusive CD-block totals found")
        numeric = total.copy()
        for column in POPULATION_COLUMNS:
            numeric[column] = pd.to_numeric(numeric[column], errors="raise")
        pieces.append(
            numeric.groupby(["State", "District"], as_index=False)[POPULATION_COLUMNS].sum()
        )
    return pd.concat(pieces).sort_values(["State", "District"]).reset_index(drop=True)
