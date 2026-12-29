"""Parser for ZwiftInsider RoboPacer cycling route schedule HTML."""

import re
from datetime import date
from typing import List, Optional, Tuple
from bs4 import BeautifulSoup, Tag

from .models import DEFAULT_ROBOPACER_SWAP_NOTE, RoboPacerEvent, RoboPacerRoute

BG_COLOR_CATEGORY_MAP = {
    "#fbfb8c": "D",
    "#0099ff": "C",
    "#3eaa3e": "B",
    "#cc3300": "A",
}

MONTH_NAME_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

WEEKDAY_MAP = {
    "mon": 0, "monday": 0,
    "tue": 1, "tues": 1, "tuesday": 1,
    "wed": 2, "wednesday": 2,
    "thu": 3, "thur": 3, "thurs": 3, "thursday": 3,
    "fri": 4, "friday": 4,
    "sat": 5, "saturday": 5,
    "sun": 6, "sunday": 6,
}

PACER_HEADER_RE = re.compile(
    r"^([A-Za-z][A-Za-z\s'-]*?)\s*,\s*([0-9]+(?:\.[0-9]+)?\s*W/kg)$",
    re.IGNORECASE,
)

# e.g. "Monday, December 28"
# e.g. "Monday-Wednesday, January 4-6"
# e.g. "Saturday-Monday, January 30-February 1"
# e.g. "Wednesday-Friday, Dec 31 - Jan 2"
HEADING_RE = re.compile(
    r"^\s*(?P<weekdays>[A-Za-z]+(?:\s*[-–—]\s*[A-Za-z]+)?)\s*,\s*"
    r"(?P<start_month>[A-Za-z]+)\s+(?P<start_day>\d{1,2})"
    r"(?:\s*[-–—]\s*(?:(?P<end_month>[A-Za-z]+)\s+)?(?P<end_day>\d{1,2}))?\s*$"
)

BG_COLOR_RE = re.compile(r"background-color\s*:\s*(#[0-9a-fA-F]{3,6})", re.IGNORECASE)
SWAP_TIME_RE = re.compile(r"swap\s+at\s+([^.]+)", re.IGNORECASE)


def _category_from_wkg(wkg_text: str) -> str:
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)", wkg_text)
    if not match:
        return ""
    val = float(match.group(1))
    if val < 2.5:
        return "D"
    if val < 3.2:
        return "C"
    if val < 4.0:
        return "B"
    return "A"


def _infer_category(style: str, wkg_text: str) -> str:
    match = BG_COLOR_RE.search(style or "")
    if match:
        color = match.group(1).lower()
        if color in BG_COLOR_CATEGORY_MAP:
            return BG_COLOR_CATEGORY_MAP[color]
    return _category_from_wkg(wkg_text)


def extract_reference_date(soup: BeautifulSoup) -> Optional[date]:
    """Extracts article modified or published date from meta tags."""
    for prop in ("article:modified_time", "article:published_time"):
        meta = soup.find("meta", property=prop)
        if meta and meta.get("content"):
            date_match = re.match(r"^(\d{4}-\d{2}-\d{2})", meta["content"].strip())
            if date_match:
                try:
                    return date.fromisoformat(date_match.group(1))
                except ValueError:
                    continue
    return None


def _extract_swap_note(container: Tag) -> str:
    for p in container.find_all("p", limit=3):
        text = p.get_text(" ", strip=True)
        match = SWAP_TIME_RE.search(text)
        if match:
            note = match.group(1).strip()
            # Normalize spacing around slash e.g. "Time/08:00" -> "Time / 08:00"
            note = re.sub(r"\s*/\s*", " / ", note)
            return note
    return DEFAULT_ROBOPACER_SWAP_NOTE


def parse_date_range_heading(
    heading: str,
    reference_date: date,
    min_date: Optional[date] = None,
) -> Optional[Tuple[date, date]]:
    """
    Parses a RoboPacer schedule H2 heading into an inclusive (start_date, end_date) pair.
    Returns None if the heading is not a date heading (e.g. 'Questions or Comments?').
    """
    match = HEADING_RE.match(heading.strip())
    if not match:
        return None

    start_month = MONTH_NAME_MAP.get(match.group("start_month").lower())
    if start_month is None:
        return None
    start_day = int(match.group("start_day"))

    end_month_str = match.group("end_month")
    end_day_str = match.group("end_day")
    if end_day_str:
        end_day = int(end_day_str)
        end_month = MONTH_NAME_MAP.get(end_month_str.lower()) if end_month_str else start_month
        if end_month is None:
            return None
    else:
        end_month = start_month
        end_day = start_day

    base_year = (min_date or reference_date).year
    candidates: List[date] = []
    for yr in (base_year - 1, base_year, base_year + 1):
        try:
            candidates.append(date(yr, start_month, start_day))
        except ValueError:
            continue

    if not candidates:
        return None

    if min_date is not None:
        after_min = [c for c in candidates if c >= min_date]
        start_date = min(after_min) if after_min else min(
            candidates, key=lambda c: abs((c - min_date).days)
        )
    else:
        first_weekday_str = re.split(r"\s*[-–—]\s*", match.group("weekdays"))[0].lower()
        target_weekday = WEEKDAY_MAP.get(first_weekday_str)
        matching_weekday = (
            [c for c in candidates if c.weekday() == target_weekday]
            if target_weekday is not None
            else []
        )
        pool = matching_weekday if matching_weekday else candidates
        start_date = min(pool, key=lambda c: abs((c - reference_date).days))

    end_year = start_date.year + 1 if end_month < start_month else start_date.year
    try:
        end_date = date(end_year, end_month, end_day)
    except ValueError:
        return None

    return (start_date, end_date)


def _parse_pacer_card(
    card_div: Tag,
    start_date: date,
    end_date: date,
    swap_note: str,
) -> Optional[RoboPacerEvent]:
    """Parses a single RoboPacer card <div> into a RoboPacerEvent."""
    # Ignore wrapper divs that contain child divs (cards are leaf divs)
    if card_div.find("div"):
        return None

    strong = card_div.find("strong")
    if not strong:
        return None

    header_text = strong.get_text(" ", strip=True)
    header_match = PACER_HEADER_RE.match(header_text)
    if not header_match:
        return None

    raw_name, raw_wkg = header_match.group(1), header_match.group(2)
    pacer_name = raw_name.strip().title()
    wkg = re.sub(r"\s+", " ", raw_wkg.strip())
    # Preserve canonical capitalization "W/kg"
    wkg = re.sub(r"w/kg", "W/kg", wkg, flags=re.IGNORECASE)

    routes: List[RoboPacerRoute] = []
    for a in card_div.find_all("a"):
        route_name = a.get_text(" ", strip=True)
        if route_name:
            routes.append(RoboPacerRoute(name=route_name, url=a.get("href", "").strip()))

    if not routes:
        # Fallback if route links are plain text without <a> tags
        for text in card_div.stripped_strings:
            cleaned = text.strip()
            if cleaned and cleaned != header_text:
                routes.append(RoboPacerRoute(name=cleaned, url=""))

    category = _infer_category(card_div.get("style", ""), wkg)

    return RoboPacerEvent(
        start_date=start_date,
        end_date=end_date,
        pacer_name=pacer_name,
        wkg=wkg,
        category=category,
        routes=routes,
        swap_note=swap_note,
    )


def parse_robopacer_html(
    html_content: str,
    reference_date: Optional[date] = None,
) -> List[RoboPacerEvent]:
    """
    Parses ZwiftInsider RoboPacer schedule HTML into a sorted list of RoboPacerEvent objects.
    """
    soup = BeautifulSoup(html_content, "html.parser")
    ref_date = reference_date or extract_reference_date(soup) or date.today()

    container = (
        soup.select_one(".td-post-content .tdb-block-inner")
        or soup.select_one(".td-post-content")
        or soup
    )
    swap_note = _extract_swap_note(container)

    events: List[RoboPacerEvent] = []
    current_range: Optional[Tuple[date, date]] = None
    last_start_date: Optional[date] = None

    for elem in container.find_all(["h2", "div"]):
        if elem.name == "h2":
            heading_text = elem.get_text(" ", strip=True)
            parsed_range = parse_date_range_heading(
                heading_text,
                reference_date=ref_date,
                min_date=last_start_date,
            )
            if parsed_range is not None:
                current_range = parsed_range
                last_start_date = parsed_range[0]
            else:
                # Non-date section (e.g. "Questions or Comments?")
                current_range = None
        elif elem.name == "div" and current_range is not None:
            ev = _parse_pacer_card(elem, current_range[0], current_range[1], swap_note)
            if ev is not None:
                events.append(ev)

    # Deduplicate by (start_date, end_date, pacer_slug)
    unique_events = {}
    for ev in events:
        unique_events[(ev.start_date, ev.end_date, ev.pacer_slug)] = ev

    return sorted(
        unique_events.values(),
        key=lambda e: (e.start_date, e.end_date, e.wkg_value, e.pacer_name),
    )
