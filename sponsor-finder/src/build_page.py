"""Write the small data file that the search page (index.html) reads."""
import json
import os

from sponsor_finder import ALL_LEVELS, FAMILIES, build_employers, load_clean_filings

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

if __name__ == "__main__":
    filings, skipped = load_clean_filings(os.path.join(ROOT, "data"))
    employers = build_employers(filings)
    states = sorted({filing["state"] for filing in filings})
    numbers = {name: number for number, name in enumerate(employers)}

    # one list per column keeps the file small
    data = {
        "families": FAMILIES,
        "states": states,
        "names": [employer.display_name() for employer in employers.values()],
        "exempt": [int(employer.is_lottery_exempt()) for employer in employers.values()],
        "e": [numbers[f["employer"]] for f in filings],
        "f": [FAMILIES.index(f["family"]) for f in filings],
        "s": [states.index(f["state"]) for f in filings],
        "w": [round(f["wage"]) for f in filings],
        "l": [ALL_LEVELS.index(f["level"]) + 1 if f["level"] in ALL_LEVELS else 0 for f in filings],
        "n": [int(f["new_hires"] > 0) for f in filings],
    }
    path = os.path.join(ROOT, "data.json")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, separators=(",", ":"))
    print(f"Wrote {len(filings):,} filings, {os.path.getsize(path) / 1e6:.1f} MB")
