"""Point README.md's banners at today's holiday or season.

Usage:  python scripts/update_season.py               # theme for today (Vietnam time, UTC+7)
        python scripts/update_season.py 2027-02-06    # theme for that date (for testing)
        python scripts/update_season.py christmas     # force a theme (for testing)

Holidays win over seasons. Each holiday shows its banners for a few days around it,
plus its pixel greeting ribbon above the header table:

  newyear      Dec 30 - Jan 3
  tet          23rd of the 12th lunar month - 7th of the 1st lunar month
  womensday    Mar 6 - 9  and  Oct 18 - 21 (Vietnamese Women's Day)
  midautumn    11th - 16th of the 8th lunar month
  halloween    Oct 28 - Nov 1
  teachersday  Nov 18 - 21
  christmas    Dec 20 - 27

Otherwise:  spring Mar-May | summer Jun-Aug | autumn Sep-Nov | winter Dec-Feb,
with a "Have a nice day!" ribbon in the season's colour (pink, yellow, orange, blue).
Lunar dates use Ho Ngoc Duc's Vietnamese lunar calendar algorithm (UTC+7).
Prints the theme and whether README.md changed.
"""
import math
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SEASONS = ("spring", "summer", "autumn", "winter")
HOLIDAYS = ("christmas", "newyear", "tet", "womensday", "halloween", "midautumn", "teachersday")
THEMES = SEASONS + HOLIDAYS
GREETING = {"christmas": "Merry Christmas!", "newyear": "Happy New Year!", "tet": "Chúc Mừng Năm Mới!",
            "womensday": "Happy Women's Day!", "halloween": "Happy Halloween!",
            "midautumn": "Vui Tết Trung Thu!", "teachersday": "Happy Teachers' Day!",
            **{s: "Have a nice day!" for s in SEASONS}}
README = Path(__file__).resolve().parent.parent / "README.md"
RIBBON = re.compile(r"(<!-- holiday-ribbon:start -->\n).*?(<!-- holiday-ribbon:end -->)", re.S)
TZ = 7.0


# ---------- Vietnamese lunar calendar (Ho Ngoc Duc) ----------

def _jd(d, m, y):
    a = (14 - m) // 12
    y2, m2 = y + 4800 - a, m + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045


def _from_jd(jd):
    a = jd + 32044
    b = (4 * a + 3) // 146097
    c = a - (b * 146097) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    return date(b * 100 + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1)


def _new_moon_day(k):
    T = k / 1236.85
    T2, T3 = T * T, T * T * T
    dr = math.pi / 180
    jd1 = 2415020.75933 + 29.53058868 * k + 0.0001178 * T2 - 0.000000155 * T3
    jd1 += 0.00033 * math.sin((166.56 + 132.87 * T - 0.009173 * T2) * dr)
    M = 359.2242 + 29.10535608 * k - 0.0000333 * T2 - 0.00000347 * T3
    Mpr = 306.0253 + 385.81691806 * k + 0.0107306 * T2 + 0.00001236 * T3
    F = 21.2964 + 390.67050646 * k - 0.0016528 * T2 - 0.00000239 * T3
    C1 = (0.1734 - 0.000393 * T) * math.sin(M * dr) + 0.0021 * math.sin(2 * dr * M)
    C1 = C1 - 0.4068 * math.sin(Mpr * dr) + 0.0161 * math.sin(dr * 2 * Mpr)
    C1 = C1 - 0.0004 * math.sin(dr * 3 * Mpr)
    C1 = C1 + 0.0104 * math.sin(dr * 2 * F) - 0.0051 * math.sin(dr * (M + Mpr))
    C1 = C1 - 0.0074 * math.sin(dr * (M - Mpr)) + 0.0004 * math.sin(dr * (2 * F + M))
    C1 = C1 - 0.0004 * math.sin(dr * (2 * F - M)) - 0.0006 * math.sin(dr * (2 * F + Mpr))
    C1 = C1 + 0.0010 * math.sin(dr * (2 * F - Mpr)) + 0.0005 * math.sin(dr * (2 * Mpr + M))
    if T < -11:
        dt = 0.001 + 0.000839 * T + 0.0002261 * T2 - 0.00000845 * T3 - 0.000000081 * T * T3
    else:
        dt = -0.000278 + 0.000265 * T + 0.000262 * T2
    return math.floor(jd1 + C1 - dt + 0.5 + TZ / 24)


def _sun_longitude(jdn):
    T = (jdn - 2451545.0) / 36525
    T2 = T * T
    dr = math.pi / 180
    M = 357.52910 + 35999.05030 * T - 0.0001559 * T2 - 0.00000048 * T * T2
    L0 = 280.46645 + 36000.76983 * T + 0.0003032 * T2
    DL = (1.914600 - 0.004817 * T - 0.000014 * T2) * math.sin(dr * M)
    DL += (0.019993 - 0.000101 * T) * math.sin(dr * 2 * M) + 0.000290 * math.sin(dr * 3 * M)
    L = (L0 + DL) * dr
    L -= 2 * math.pi * math.floor(L / (2 * math.pi))
    return math.floor(L / math.pi * 6)


def _sun_sector(day):
    return _sun_longitude(day - 0.5 - TZ / 24)


def _month11(year):
    k = math.floor((_jd(31, 12, year) - 2415021) / 29.530588853)
    nm = _new_moon_day(k)
    return _new_moon_day(k - 1) if _sun_sector(nm) >= 9 else nm


def _leap_offset(a11):
    k = math.floor((a11 - 2415021.076998695) / 29.530588853 + 0.5)
    i, arc = 1, _sun_sector(_new_moon_day(k + 1))
    while True:
        last = arc
        i += 1
        arc = _sun_sector(_new_moon_day(k + i))
        if arc == last or i >= 14:
            return i - 1


def lunar_to_solar(day, month, year):
    """Solar date of a (non-leap) lunar day/month/year in Vietnam."""
    if month < 11:
        a11, b11 = _month11(year - 1), _month11(year)
    else:
        a11, b11 = _month11(year), _month11(year + 1)
    k = math.floor(0.5 + (a11 - 2415021.076998695) / 29.530588853)
    off = (month - 11) % 12
    if b11 - a11 > 365 and off >= _leap_offset(a11):
        off += 1
    return _from_jd(_new_moon_day(k + off) + day - 1)


# ---------- picking the theme ----------

def holiday_for(d: date):
    y = d.year
    spans = [
        ("newyear", date(y - 1, 12, 30), date(y, 1, 3)),
        ("newyear", date(y, 12, 30), date(y + 1, 1, 3)),
        ("christmas", date(y, 12, 20), date(y, 12, 27)),
        ("womensday", date(y, 3, 6), date(y, 3, 9)),
        ("womensday", date(y, 10, 18), date(y, 10, 21)),
        ("halloween", date(y, 10, 28), date(y, 11, 1)),
        ("teachersday", date(y, 11, 18), date(y, 11, 21)),
        ("midautumn", lunar_to_solar(11, 8, y), lunar_to_solar(16, 8, y)),
    ]
    for ly in (y, y + 1):        # Tet season can start in the previous solar year
        spans.append(("tet", lunar_to_solar(23, 12, ly - 1), lunar_to_solar(7, 1, ly)))
    for name, start, end in spans:
        if start <= d <= end:
            return name
    return None


def season_for(month: int) -> str:
    return {12: "winter", 1: "winter", 2: "winter",
            3: "spring", 4: "spring", 5: "spring",
            6: "summer", 7: "summer", 8: "summer"}.get(month, "autumn")


def theme_for(d: date) -> str:
    return holiday_for(d) or season_for(d.month)


def apply(text: str, theme: str) -> str:
    text = re.sub(r"Assets/banners/(?:%s)/" % "|".join(THEMES), f"Assets/banners/{theme}/", text)
    width = "78%" if theme in HOLIDAYS else "55%"     # holiday ribbons have a wider party canvas
    ribbon = (f'<p align="center"><img src="Assets/banners/{theme}/ribbon.gif" width="{width}" '
              f'alt="{GREETING[theme]}" /></p>\n')
    return RIBBON.sub(lambda m: m.group(1) + ribbon + m.group(2), text)


def main() -> None:
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    if arg in THEMES:
        theme = arg
    elif arg:
        try:
            theme = theme_for(date.fromisoformat(arg))
        except ValueError:
            sys.exit(f"expected a date (YYYY-MM-DD) or one of: {', '.join(THEMES)}")
    else:
        theme = theme_for(datetime.now(timezone(timedelta(hours=7))).date())

    text = README.read_text(encoding="utf-8")
    new = apply(text, theme)
    if new != text:
        README.write_text(new, encoding="utf-8")
    print(f"theme={theme} changed={'yes' if new != text else 'no'}")


if __name__ == "__main__":
    main()
