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
        self.assertIn("| [KuCoin](https://cryptomarkets.cc/exchanges/withdrawals/kucoin) | none | GALA |", page)
        self.assertIn("| [XT.COM](https://cryptomarkets.cc/exchanges/withdrawals/xt) | MANTA network | MANTA network | 1 notice without a word of reopening", page)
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
        self.assertIn("| [Bitstamp](https://cryptomarkets.cc/exchanges/withdrawals/bitstamp) | none | none |", page)

    def test_without_the_live_data_nothing_is_claimed_about_it(self):
        page = u.readme({**D, "closedNow": None})
        self.assertNotIn("Coins closed right now", page)
        self.assertIn("MANTA network (XT.COM, Dec 26, 2026)", page)

    def test_a_known_reopening_is_never_lost(self):
        opened = {**u.row(N), "opened_again_utc": "2026-12-27T01:00Z"}
        self.assertEqual(u.merge([opened], D)[0]["opened_again_utc"], "2026-12-27T01:00Z")
        self.assertEqual(len(u.merge([opened], D)), 1)

    GAPS = {"pricesReadAt": "2026-12-27T00:40:44.000Z", "coins": [
        {"asset": "SIREN", "exchangeId": "gate", "exchange": "Gate", "price": 0.01972, "medianElsewhere": 0.01008, "exchangesElsewhere": 2, "gapPct": 95.6, "closedBy": "the exchange's own data"},
        {"asset": "GALA", "exchangeId": "mexc", "exchange": "MEXC", "price": 0.000788, "medianElsewhere": 0.000851, "exchangesElsewhere": 3, "gapPct": -7.4, "closedBy": "notice, no resume notice yet"}]}

    def test_the_price_beside_a_closed_wallet(self):
        page = u.readme({**D, "priceGaps": self.GAPS})
        self.assertIn("SIREN on Gate, 95.6% above the other exchanges; GALA on MEXC, 7.4% below the other exchanges.", page)
        self.assertIn("| [SIREN](https://cryptomarkets.cc/markets/siren) | [Gate](https://cryptomarkets.cc/exchanges/withdrawals/gate) | $0.01972 | $0.01008 on 2 | 95.6% above | its own open data |", page)
        self.assertIn("| $0.000788 | $0.000851 on 3 | 7.4% below | its notice |", page)
        self.assertNotIn("come apart", u.readme(D))
        self.assertEqual((u.usd(1234.5), u.usd(0.00001), u.usd(0.5)), ("$1,234.50", "$0.00001", "$0.5"))

    def test_the_widest_gap_of_a_day_stays(self):
        first = u.merge_gaps([], {"priceGaps": self.GAPS})
        self.assertEqual([(r["day_utc"], r["coin"], r["gap_pct"]) for r in first], [("2026-12-27", "SIREN", "95.6"), ("2026-12-27", "GALA", "-7.4")])
        less = {"priceGaps": {**self.GAPS, "coins": [{**self.GAPS["coins"][0], "gapPct": 40.0}, {**self.GAPS["coins"][1], "gapPct": -9.0}]}}
        self.assertEqual([r["gap_pct"] for r in u.merge_gaps(first, less)], ["95.6", "-9.0"])
        self.assertEqual(u.merge_gaps(first, D), first)

    def test_what_opened_again(self):
        live = {**D["closedNow"], "openedAgain": {"coins": [{"exchangeId": "kucoin", "exchange": "KuCoin", "asset": "ZIL", "opened": "both", "closedSince": None, "openSince": "2026-12-27T00:46:00.000Z"}]}}
        self.assertIn("| Dec 27, 2026, 00:46 UTC | [KuCoin](https://cryptomarkets.cc/exchanges/withdrawals/kucoin) | [ZIL](https://cryptomarkets.cc/markets/zil) | deposits and withdrawals | before Dec 25, 2026 |", u.readme({**D, "closedNow": live}))

    def test_words(self):
        self.assertEqual(u.names(["A", "B", "C"]), "A, B and C")
        self.assertEqual(u.hours(1), "1 hour")
        self.assertEqual(u.hours(72), "3 days")
        self.assertEqual(u.few([str(i) for i in range(16)], 14).split(" and ")[1], "2 more")


if __name__ == "__main__":
    unittest.main()
