"""iCalendar (.ics) generator for Zwift Climb Portal schedules."""

from collections import defaultdict
from datetime import date, timedelta, datetime, timezone
from typing import Dict, List, Literal
from icalendar import Calendar, Event, vDate

from .models import (
    ROBOPACER_SCHEDULE_URL,
    ClimbEvent,
    RoboPacerEvent,
    build_consolidated_robopacer_events,
)


def generate_icalendar(
    events: List[ClimbEvent],
    mode: Literal["individual", "consolidated"] = "individual",
    calendar_name: str = "Zwift Climb Portal Schedule",
) -> bytes:
    """
    Generates iCalendar (.ics) byte data from a list of ClimbEvents.

    :param events: List of ClimbEvent objects.
    :param mode: 'individual' (3 events per day) or 'consolidated' (1 summary event per day).
    :param calendar_name: Name of the calendar.
    :return: iCalendar file content as bytes.
    """
    cal = Calendar()
    cal.add("prodid", "-//Zwift Climb Portal Schedule Sync//EN")
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("x-wr-calname", calendar_name)
    cal.add("x-wr-caldesc", "Zwift Climb Portal scheduled climbs scraped from ZwiftInsider.")
    cal.add("method", "PUBLISH")

    now = datetime.now(timezone.utc)

    if mode == "individual":
        for ev in events:
            vevent = Event()
            vevent.add("summary", ev.event_title)
            vevent.add("description", ev.event_description)
            vevent.add("dtstamp", now)
            # All-day event: DTSTART is start date, DTEND is start date + 1 day
            vevent.add("dtstart", vDate(ev.date))
            vevent.add("dtend", vDate(ev.date + timedelta(days=1)))
            vevent.add("uid", ev.uid)
            vevent.add("categories", ["Zwift", "Cycling", ev.category_name])
            if ev.url:
                vevent.add("url", ev.url)
            cal.add_component(vevent)

    elif mode == "consolidated":
        # Group by date
        grouped = defaultdict(list)
        for ev in events:
            grouped[ev.date].append(ev)

        for event_date, day_events in sorted(grouped.items()):
            vevent = Event()

            # Titles summary
            climbs_summary = " / ".join(e.climb_name for e in day_events)
            summary = f"[Zwift Climb Portal] {climbs_summary}"

            # Description details
            desc_lines = [f"Zwift Climb Portal - {event_date.strftime('%Y-%m-%d')}"]
            for e in day_events:
                badge = f" ({e.extra_info})" if e.extra_info else ""
                desc_lines.append(f"\n• {e.category_name} ({e.world}):")
                desc_lines.append(f"  {e.climb_name}{badge}")
                if e.url:
                    desc_lines.append(f"  {e.url}")

            desc_lines.append("\nSchedule source: https://zwiftinsider.com/climb-portal-schedule/")

            vevent.add("summary", summary)
            vevent.add("description", "\n".join(desc_lines))
            vevent.add("dtstamp", now)
            vevent.add("dtstart", vDate(event_date))
            vevent.add("dtend", vDate(event_date + timedelta(days=1)))
            vevent.add("uid", f"zwift-climb-consolidated-{event_date.strftime('%Y%m%d')}@climbportal")
            vevent.add("categories", ["Zwift", "Cycling"])
            cal.add_component(vevent)

    return cal.to_ical()


def generate_robopacer_icalendar(
    events: List[RoboPacerEvent],
    mode: Literal["consolidated", "individual"] = "consolidated",
    calendar_name: str = "Zwift RoboPacer",
) -> bytes:
    """
    Generates iCalendar (.ics) byte data from a list of RoboPacerEvents.

    Multi-day periods are represented as spanning all-day events
    (DTSTART = start_date, DTEND = end_date + 1 day per RFC 5545).
    """
    cal = Calendar()
    cal.add("prodid", "-//Zwift RoboPacer Schedule Sync//EN")
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("x-wr-calname", calendar_name)
    cal.add("x-wr-caldesc", "Zwift RoboPacer cycling route rotation schedule scraped from ZwiftInsider.")
    cal.add("method", "PUBLISH")

    now = datetime.now(timezone.utc)

    if mode == "individual":
        for ev in events:
            vevent = Event()
            vevent.add("summary", ev.event_title)
            vevent.add("description", ev.event_description)
            vevent.add("dtstamp", now)
            vevent.add("dtstart", vDate(ev.start_date))
            vevent.add("dtend", vDate(ev.end_date + timedelta(days=1)))
            vevent.add("uid", ev.uid)
            vevent.add("categories", ["Zwift", "Cycling", "RoboPacer", ev.pacer_name])
            first_url = ev.routes[0].url if ev.routes and ev.routes[0].url else ROBOPACER_SCHEDULE_URL
            vevent.add("url", first_url)
            cal.add_component(vevent)

    elif mode == "consolidated":
        for cev in build_consolidated_robopacer_events(events):
            vevent = Event()
            vevent.add("summary", cev.event_title)
            vevent.add("description", cev.event_description)
            vevent.add("dtstamp", now)
            vevent.add("dtstart", vDate(cev.start_date))
            vevent.add("dtend", vDate(cev.end_date + timedelta(days=1)))
            vevent.add("uid", cev.uid)
            vevent.add("categories", ["Zwift", "Cycling", "RoboPacer"])
            vevent.add("url", ROBOPACER_SCHEDULE_URL)
            cal.add_component(vevent)

    return cal.to_ical()


def generate_robopacer_per_pacer_icalendars(
    events: List[RoboPacerEvent],
) -> Dict[str, bytes]:
    """Generates one iCalendar (.ics) byte payload per RoboPacer keyed by pacer_slug."""
    grouped: Dict[str, List[RoboPacerEvent]] = defaultdict(list)
    for ev in events:
        grouped[ev.pacer_slug].append(ev)

    result: Dict[str, bytes] = {}
    for slug, pacer_events in sorted(grouped.items()):
        sorted_events = sorted(pacer_events, key=lambda e: (e.start_date, e.end_date))
        first = sorted_events[0]
        cal_name = f"Zwift RoboPacer - {first.pacer_name} ({first.wkg})"
        result[slug] = generate_robopacer_icalendar(
            sorted_events,
            mode="individual",
            calendar_name=cal_name,
        )
    return result
