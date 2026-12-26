"""python3 -m unittest"""
import unittest
import update as u

N = {"exchange": "XT.COM", "asset": None, "network": "MANTA", "suspended": "both", "publishedAt": "2026-12-26T02:15:18.000Z", "effectiveAt": None, "effectiveLater": False, "title": "Suspension | of [MANTA] <b>", "url": "https://x/1"}
C = {"asset": "GALA", "withdrawalsClosedOn": ["Gate"], "depositsClosedOn": ["Gate", "KuCoin"], "firstSeenClosedAt": None}
D = {"updatedAt": "2026-12-26T21:42:54.000Z", "windowDays": 30, "resumed": [], "networkSupportEnded": [], "olderStatusUnknown": [], "noResumeNoticeYet": [N],
     "closedNow": {"readAt": "2026-12-26T21:44:00.000Z", "exchanges": [{"exchange": "Gate", "readAt": "2026-12-26T21:44:00.000Z"}, {"exchange": "KuCoin", "readAt": "2026-12-26T21:44:00.000Z"}], "coins": [C]}}


class Page(unittest.TestCase):
    def test_what_is_closed_where(self):
        page = u.readme(D)
        self.assertIn("As of Dec 26, 2026, 21:44 UTC, 1 coin is closed for withdrawal or deposit on Gate and KuCoin", page)
        self.assertIn("| [GALA](https://cryptomarkets.cc/markets/gala) | Gate | Gate, KuCoin |", page)
        self.assertIn("| KuCoin | none | GALA |", page)
        self.assertIn("| XT.COM | MANTA network | MANTA network | 1 notice without a word of reopening", page)
        self.assertIn("Suspension \\| of \\[MANTA\\] &lt;b>", page)

    def test_without_the_live_data_nothing_is_claimed_about_it(self):
        page = u.readme({**D, "closedNow": None})
        self.assertNotIn("Coins closed right now", page)
        self.assertIn("MANTA network (XT.COM, Dec 26, 2026)", page)

    def test_a_known_reopening_is_never_lost(self):
        opened = {**u.row(N), "opened_again_utc": "2026-12-27T01:00Z"}
        self.assertEqual(u.merge([opened], D)[0]["opened_again_utc"], "2026-12-27T01:00Z")
        self.assertEqual(len(u.merge([opened], D)), 1)

    def test_words(self):
        self.assertEqual(u.names(["A", "B", "C"]), "A, B and C")
        self.assertEqual(u.hours(1), "1 hour")
        self.assertEqual(u.hours(72), "3 days")
        self.assertEqual(u.few([str(i) for i in range(16)], 14).split(" and ")[1], "2 more")


if __name__ == "__main__":
    unittest.main()
