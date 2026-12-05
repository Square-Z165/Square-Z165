"""Point README.md's section banners at the current season.

Usage:  python scripts/update_season.py            # season from today's month
        python scripts/update_season.py autumn     # force a season (for testing)

Months use Vietnam time (UTC+7):
  spring  Mar-May   |   summer  Jun-Aug   |   autumn  Sep-Nov   |   winter  Dec-Feb
Prints the season and whether README.md changed.
"""
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEASONS = ("spring", "summer", "autumn", "winter")
README = Path(__file__).resolve().parent.parent / "README.md"


def season_for(month: int) -> str:
    return {12: "winter", 1: "winter", 2: "winter",
            3: "spring", 4: "spring", 5: "spring",
            6: "summer", 7: "summer", 8: "summer"}.get(month, "autumn")


def main() -> None:
    if len(sys.argv) > 1:
        season = sys.argv[1].lower()
        if season not in SEASONS:
            sys.exit(f"unknown season {season!r}; pick one of {', '.join(SEASONS)}")
    else:
        season = season_for(datetime.now(timezone(timedelta(hours=7))).month)

    text = README.read_text(encoding="utf-8")
    new = re.sub(r"Assets/banners/(?:%s)/" % "|".join(SEASONS), f"Assets/banners/{season}/", text)
    if new != text:
        README.write_text(new, encoding="utf-8")
    print(f"season={season} changed={'yes' if new != text else 'no'}")


if __name__ == "__main__":
    main()
