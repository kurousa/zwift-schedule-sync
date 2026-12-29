import unittest
from datetime import date
from src.robopacer_parser import (
    parse_date_range_heading,
    parse_robopacer_html,
)

SAMPLE_HTML = """
<!doctype html>
<html>
<head>
  <meta property="article:published_time" content="2026-11-25T16:00:00+00:00" />
  <meta property="article:modified_time" content="2026-12-28T19:46:12+00:00" />
</head>
<body>
  <div class="td-post-content">
    <div class="tdb-block-inner td-fix-index">
      <p>According to Zwift, Robopacers swap at 00:00 Pacific Time/08:00 UTC.</p>
      <div class="ad-banner"><strong>NOT A PACER, 99</strong></div>
      <h2 class="wp-block-heading">Thursday, December 31</h2>
      <div style="background-color:#cc3300;border-radius:10px;">
        <span><strong>CONSTANCE, 4.2 W/kg</strong></span><br/>
        <a href="https://zwiftinsider.com/route/big-flat-8/">Big Flat 8</a><br/>
        <a href="https://zwiftinsider.com/route/three-village-loop/">Three Village Loop</a>
      </div>
      <div style="background-color:#fbfb8c;border-radius:10px;">
        <span><strong>SOFIA, 0.8 W/kg</strong></span><br/>
        <a href="https://zwiftinsider.com/route/beach-island-loop/">Beach Island Loop</a><br/>
        <a href="https://zwiftinsider.com/route/castle-crit/">Castle Crit</a>
      </div>
      <div style="background-color:#0099ff;border-radius:10px;">
        <span><strong>COCO, 2.6 W/kg</strong></span><br/>
        <a href="https://zwiftinsider.com/route/flat-route/">Flat Route</a><br/>
        <a href="https://zwiftinsider.com/route/classique/">Classique</a>
      </div>
      <div style="background-color:#3eaa3e;border-radius:10px;">
        <span><strong>GENIE, 3.7 W/kg</strong></span><br/>
        <a href="https://zwiftinsider.com/route/the-big-ring/">The Big Ring</a><br/>
        <a href="https://zwiftinsider.com/route/london-flat/">London Flat</a>
      </div>
      <div style="clear:left;"></div>
      <h2 class="wp-block-heading">Friday, January 1</h2>
      <div style="background-color:#fbfb8c;border-radius:10px;">
        <span><strong>SOFIA, 0.8 W/kg</strong></span><br/>
        <a href="https://zwiftinsider.com/route/watts-of-the-wild/">Watts of the Wild</a><br/>
        <a href="https://zwiftinsider.com/route/castle-crit/">Castle Crit</a>
      </div>
      <h2 class="wp-block-heading">Monday–Wednesday, January 4–6</h2>
      <div style="background-color:#0099ff;border-radius:10px;">
        <span><strong>COCO, 2.6 W/kg</strong></span><br/>
        <a href="https://zwiftinsider.com/route/tempus-fugit/">Tempus Fugit</a><br/>
        <a href="https://zwiftinsider.com/route/classique-reverse/">Classique Reverse</a>
      </div>
      <h2 class="wp-block-heading">Questions or Comments?</h2>
      <div style="background-color:#fbfb8c;border-radius:10px;">
        <span><strong>SOFIA, 0.8 W/kg</strong></span><br/>
        <a href="https://zwiftinsider.com/route/ignored/">Ignored Route</a>
      </div>
    </div>
  </div>
</body>
</html>
"""


class TestRoboPacerParser(unittest.TestCase):

    def test_parse_date_range_heading_variants(self):
        ref = date(2026, 12, 28)

        # Single day
        self.assertEqual(
            parse_date_range_heading("Monday, December 28", ref),
            (date(2026, 12, 28), date(2026, 12, 28)),
        )
        # Year rollover using min_date
        self.assertEqual(
            parse_date_range_heading("Friday, January 1", ref, min_date=date(2026, 12, 31)),
            (date(2027, 1, 1), date(2027, 1, 1)),
        )
        # Same month range with en-dash
        self.assertEqual(
            parse_date_range_heading("Monday–Wednesday, January 4–6", ref, min_date=date(2027, 1, 1)),
            (date(2027, 1, 4), date(2027, 1, 6)),
        )
        # Cross-month range
        self.assertEqual(
            parse_date_range_heading("Saturday-Monday, January 30-February 1", ref, min_date=date(2027, 1, 28)),
            (date(2027, 1, 30), date(2027, 2, 1)),
        )
        # Cross-year range with abbreviated months (2026-12-31 is Thursday)
        self.assertEqual(
            parse_date_range_heading("Thursday-Saturday, Dec 31 - Jan 2", ref),
            (date(2026, 12, 31), date(2027, 1, 2)),
        )
        # Non-date heading
        self.assertIsNone(parse_date_range_heading("Questions or Comments?", ref))

    def test_parse_robopacer_html(self):
        events = parse_robopacer_html(SAMPLE_HTML)

        # 4 pacers on Dec 31 + 1 on Jan 1 + 1 on Jan 4-6; footer section ignored
        self.assertEqual(len(events), 6)

        # Dec 31 events sorted ascending by W/kg
        dec31 = [e for e in events if e.start_date == date(2026, 12, 31)]
        self.assertEqual([e.pacer_name for e in dec31], ["Sofia", "Coco", "Genie", "Constance"])
        self.assertEqual([e.category for e in dec31], ["D", "C", "B", "A"])
        self.assertEqual(dec31[0].routes[0].name, "Beach Island Loop")
        self.assertEqual(dec31[0].routes[0].url, "https://zwiftinsider.com/route/beach-island-loop/")
        self.assertEqual(dec31[0].swap_note, "00:00 Pacific Time / 08:00 UTC")

        # Year rollover check
        jan1 = [e for e in events if e.start_date == date(2027, 1, 1)]
        self.assertEqual(len(jan1), 1)
        self.assertEqual(jan1[0].end_date, date(2027, 1, 1))

        # Multi-day range check
        jan4 = [e for e in events if e.start_date == date(2027, 1, 4)]
        self.assertEqual(len(jan4), 1)
        self.assertEqual(jan4[0].end_date, date(2027, 1, 6))
        self.assertEqual(jan4[0].pacer_name, "Coco")


if __name__ == "__main__":
    unittest.main()
