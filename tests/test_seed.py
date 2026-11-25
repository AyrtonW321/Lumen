from datetime import datetime

from lumen.callbacks import callbacks
from lumen.leads import list_leads
from lumen.seed import REAL_PATH, main, seed
from tests.base import DbTestCase

NOW = datetime(2026, 11, 25, 10)


class SeedTests(DbTestCase):
    def test_demo_covers_every_list_and_callback_section(self):
        self.assertEqual(seed(self.conn, NOW), 100)
        rows = list_leads(self.conn, today=NOW.date())
        self.assertEqual({r["source"] for r in rows}, {"new", "follow-up", "winner", "loser"})
        self.assertIn("Doesn't call back", {b for r in rows for b in r["badges"]})
        self.assertEqual({r["section"] for r in callbacks(self.conn, NOW)}, {"expecting", "overdue", "today", "upcoming"})

    def test_refuses_real_database(self):
        with self.assertRaises(SystemExit):
            main(REAL_PATH)
