import unittest
from datetime import date
from unittest.mock import MagicMock

from src.models import RoboPacerEvent, RoboPacerRoute, build_consolidated_robopacer_events
from src.ical_builder import (
    generate_robopacer_icalendar,
    generate_robopacer_per_pacer_icalendars,
)
from src.gcal_client import GoogleCalendarSync


class TestRoboPacerICalBuilder(unittest.TestCase):

    def setUp(self):
        self.events = [
            RoboPacerEvent(
                start_date=date(2027, 1, 4),
                end_date=date(2027, 1, 6),
                pacer_name="Sofia",
                wkg="0.8 W/kg",
                category="D",
                routes=[
                    RoboPacerRoute(name="Tempus Fugit", url="https://zwiftinsider.com/route/tempus-fugit/"),
                    RoboPacerRoute(name="Classique Reverse", url="https://zwiftinsider.com/route/classique-reverse/"),
                ],
            ),
            RoboPacerEvent(
                start_date=date(2027, 1, 4),
                end_date=date(2027, 1, 6),
                pacer_name="Coco",
                wkg="2.6 W/kg",
                category="C",
                routes=[
                    RoboPacerRoute(name="Flat Route", url="https://zwiftinsider.com/route/flat-route/"),
                    RoboPacerRoute(name="London Flat", url="https://zwiftinsider.com/route/london-flat/"),
                ],
            ),
        ]

    def test_consolidated_mode_multi_day(self):
        ical_bytes = generate_robopacer_icalendar(self.events, mode="consolidated")
        content = ical_bytes.decode("utf-8")
        self.assertIn("BEGIN:VCALENDAR", content)
        self.assertEqual(content.count("BEGIN:VEVENT"), 1)
        # Inclusive Jan 4..Jan 6 -> exclusive DTEND Jan 7
        self.assertIn("DTSTART:20270104", content)
        self.assertIn("DTEND:20270107", content)
        self.assertIn("UID:zwift-robopacer-consolidated-20270104-20270106@robopacer", content)
        self.assertIn("Sofia (0.8 W/kg", content)
        self.assertIn("Coco (2.6 W/kg", content)

    def test_individual_mode_multi_day(self):
        ical_bytes = generate_robopacer_icalendar(self.events, mode="individual")
        content = ical_bytes.decode("utf-8")
        self.assertEqual(content.count("BEGIN:VEVENT"), 2)
        self.assertIn("SUMMARY:[Coco 2.6 W/kg] Flat Route / London Flat", content)
        self.assertIn("DTSTART:20270104", content)
        self.assertIn("DTEND:20270107", content)

    def test_per_pacer_icalendars(self):
        per_pacer = generate_robopacer_per_pacer_icalendars(self.events)
        self.assertEqual(set(per_pacer.keys()), {"sofia", "coco"})
        coco_ics = per_pacer["coco"].decode("utf-8")
        self.assertIn("X-WR-CALNAME:Zwift RoboPacer - Coco (2.6 W/kg)", coco_ics)
        self.assertEqual(coco_ics.count("BEGIN:VEVENT"), 1)

    def test_gcal_sync_multi_day_create_and_update(self):
        mock_service = MagicMock()
        mock_events = mock_service.events.return_value

        # Case 1: Create new multi-day consolidated event
        mock_events.list.return_value.execute.return_value = {"items": []}
        client = GoogleCalendarSync(mock_service)
        consolidated = build_consolidated_robopacer_events(self.events)
        stats = client.sync_events("cal-id", consolidated)
        self.assertEqual(stats, {"created": 1, "updated": 0, "skipped": 0})
        inserted_body = mock_events.insert.call_args.kwargs["body"]
        self.assertEqual(inserted_body["start"]["date"], "2027-01-04")
        self.assertEqual(inserted_body["end"]["date"], "2027-01-07")

        # Case 2: Existing event has stale end date -> triggers update
        mock_events.list.return_value.execute.return_value = {
            "items": [{
                "id": "evt-1",
                "summary": consolidated[0].event_title,
                "description": consolidated[0].event_description,
                "start": {"date": "2027-01-04"},
                "end": {"date": "2027-01-06"},
            }]
        }
        stats2 = client.sync_events("cal-id", consolidated)
        self.assertEqual(stats2, {"created": 0, "updated": 1, "skipped": 0})
        mock_events.update.assert_called_once()


if __name__ == "__main__":
    unittest.main()
