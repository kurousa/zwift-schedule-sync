import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional

ROBOPACER_SCHEDULE_URL = "https://zwiftinsider.com/robopacer-schedule/"
DEFAULT_ROBOPACER_SWAP_NOTE = "00:00 Pacific Time / 08:00 UTC"


@dataclass
class ClimbEvent:
    """Represents a single scheduled climb in Zwift Climb Portal."""
    date: date
    climb_name: str
    category_id: str
    category_name: str
    world: str
    url: str = ""
    extra_info: str = ""

    @property
    def uid(self) -> str:
        """Unique ID for iCalendar / Google Calendar deduplication."""
        return f"zwift-climb-{self.date.strftime('%Y%m%d')}-{self.category_id}@climbportal"

    @property
    def event_title(self) -> str:
        """Formatted title for individual calendar event."""
        badge = f" ({self.extra_info})" if self.extra_info else ""
        return f"[Zwift Climb] {self.climb_name}{badge} - {self.category_name} ({self.world})"

    @property
    def event_description(self) -> str:
        """Formatted description for calendar event."""
        lines = [
            f"Zwift Climb Portal: {self.climb_name}",
            f"Type: {self.category_name}",
            f"World: {self.world}",
        ]
        if self.extra_info:
            lines.append(f"Bonus: {self.extra_info}")
        if self.url:
            lines.append(f"More info: {self.url}")
        lines.append("\nSchedule source: https://zwiftinsider.com/climb-portal-schedule/")
        return "\n".join(lines)


@dataclass
class RoboPacerRoute:
    """Represents a single route assigned to a RoboPacer."""
    name: str
    url: str = ""


@dataclass
class RoboPacerEvent:
    """Represents a scheduled route assignment for a single RoboPacer over a date range."""
    start_date: date
    end_date: date
    pacer_name: str
    wkg: str
    category: str = ""
    routes: List[RoboPacerRoute] = field(default_factory=list)
    swap_note: str = DEFAULT_ROBOPACER_SWAP_NOTE

    @property
    def date(self) -> date:
        """Alias for start_date for compatibility with single-date consumers."""
        return self.start_date

    @property
    def pacer_slug(self) -> str:
        """Filesystem- and UID-safe slug for the RoboPacer."""
        return re.sub(r"[^a-z0-9]+", "-", self.pacer_name.lower()).strip("-") or "pacer"

    @property
    def wkg_value(self) -> float:
        """Numeric W/kg value for sorting."""
        match = re.search(r"([0-9]+(?:\.[0-9]+)?)", self.wkg)
        return float(match.group(1)) if match else 0.0

    @property
    def uid(self) -> str:
        """Unique ID for iCalendar / Google Calendar deduplication."""
        return (
            f"zwift-robopacer-{self.start_date.strftime('%Y%m%d')}-"
            f"{self.end_date.strftime('%Y%m%d')}-{self.pacer_slug}@robopacer"
        )

    @property
    def event_title(self) -> str:
        """Formatted title for individual RoboPacer calendar event."""
        routes_text = " / ".join(r.name for r in self.routes)
        return f"[{self.pacer_name} {self.wkg}] {routes_text}" if routes_text else f"[{self.pacer_name} {self.wkg}]"

    @property
    def event_description(self) -> str:
        """Formatted description for individual RoboPacer calendar event."""
        cat_str = f", Cat {self.category}" if self.category else ""
        period_line = (
            f"Date: {self.start_date.strftime('%Y-%m-%d')}"
            if self.start_date == self.end_date
            else f"Period: {self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}"
        )
        lines = [
            f"Zwift RoboPacer: {self.pacer_name} ({self.wkg}{cat_str})",
            period_line,
        ]
        if self.routes:
            lines.append("Routes:")
            for r in self.routes:
                if r.url:
                    lines.append(f"- {r.name} ({r.url})")
                else:
                    lines.append(f"- {r.name}")
        if self.swap_note:
            lines.append(f"Swap time: {self.swap_note}")
        lines.append(f"\nSchedule source: {ROBOPACER_SCHEDULE_URL}")
        return "\n".join(lines)


@dataclass
class RoboPacerConsolidatedEvent:
    """Represents all RoboPacers scheduled for a single date range as one summary event."""
    start_date: date
    end_date: date
    events: List[RoboPacerEvent]
    swap_note: str = DEFAULT_ROBOPACER_SWAP_NOTE

    @property
    def date(self) -> date:
        """Alias for start_date for compatibility with single-date consumers."""
        return self.start_date

    @property
    def uid(self) -> str:
        """Unique ID for iCalendar / Google Calendar deduplication."""
        return (
            f"zwift-robopacer-consolidated-{self.start_date.strftime('%Y%m%d')}-"
            f"{self.end_date.strftime('%Y%m%d')}@robopacer"
        )

    @property
    def event_title(self) -> str:
        """Formatted title for consolidated RoboPacer calendar event."""
        if len(self.events) <= 3:
            summary = " / ".join(f"{e.pacer_name} ({e.wkg})" for e in self.events)
            return f"[Zwift RoboPacer] {summary}"
        return f"[Zwift RoboPacer] Route Schedule ({len(self.events)} Pacers)"

    @property
    def event_description(self) -> str:
        """Formatted description listing all RoboPacers and routes in this period."""
        period_str = (
            self.start_date.strftime("%Y-%m-%d")
            if self.start_date == self.end_date
            else f"{self.start_date.strftime('%Y-%m-%d')} to {self.end_date.strftime('%Y-%m-%d')}"
        )
        lines = [f"Zwift RoboPacer Schedule - {period_str}"]
        if self.swap_note:
            lines.append(f"Swap time: {self.swap_note}")
        for ev in self.events:
            cat_str = f", Cat {ev.category}" if ev.category else ""
            lines.append(f"\n• {ev.pacer_name} ({ev.wkg}{cat_str}):")
            for r in ev.routes:
                if r.url:
                    lines.append(f"  - {r.name} ({r.url})")
                else:
                    lines.append(f"  - {r.name}")
        lines.append(f"\nSchedule source: {ROBOPACER_SCHEDULE_URL}")
        return "\n".join(lines)


def build_consolidated_robopacer_events(
    events: List[RoboPacerEvent],
) -> List[RoboPacerConsolidatedEvent]:
    """Groups RoboPacerEvents by (start_date, end_date) into consolidated events."""
    grouped: dict[tuple[date, date], List[RoboPacerEvent]] = defaultdict(list)
    for ev in events:
        grouped[(ev.start_date, ev.end_date)].append(ev)

    consolidated: List[RoboPacerConsolidatedEvent] = []
    for (start_date, end_date), group in sorted(grouped.items()):
        sorted_group = sorted(group, key=lambda e: (e.wkg_value, e.pacer_name))
        swap_note = sorted_group[0].swap_note if sorted_group else DEFAULT_ROBOPACER_SWAP_NOTE
        consolidated.append(
            RoboPacerConsolidatedEvent(
                start_date=start_date,
                end_date=end_date,
                events=sorted_group,
                swap_note=swap_note,
            )
        )
    return consolidated
