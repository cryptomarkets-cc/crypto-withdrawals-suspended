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

    def test_the_status_pages_speak_for_themselves(self):
        inc = {"exchange": "Kraken", "title": "Onyx (XCN) deposits degraded performance.", "says": "Deposits are | disabled.", "since": "2026-12-24T13:48:50.000Z", "url": "https://stspg.io/a"}
        page = u.readme({**D, "closedNow": {**D["closedNow"], "statusPages": [inc]}})
        self.assertIn("On their own status pages: Kraken: Onyx (XCN) deposits degraded performance (since Dec 24, 2026).", page)
        self.assertIn("| Dec 24, 2026, 13:48 UTC | Kraken | [Onyx (XCN) deposits degraded performance.](https://stspg.io/a) | Deposits are \\| disabled. |", page)
        self.assertNotIn("status pages now", u.readme(D))

    def test_an_exchange_with_nothing_closed_is_not_named_as_closed(self):
        live = {**D["closedNow"], "exchanges": [*D["closedNow"]["exchanges"], {"exchange": "Bitstamp", "readAt": "2026-12-26T21:44:00.000Z"}]}
        page = u.readme({**D, "closedNow": live})
        self.assertIn("1 coin is closed for withdrawal or deposit on Gate and KuCoin, by", page)
        self.assertIn("| Bitstamp | none | none |", page)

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
