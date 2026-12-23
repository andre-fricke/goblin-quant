import unittest

from lot_audit import Lot, Receipt as R, Review, reconcile


class LotTest(unittest.TestCase):
    def replay(self, *rows, available=200000, room=168000):
        return reconcile(rows, unit_cost=4200, requested=40,
                         available=available, item_room=room)

    def test_abort_partial_purchase_and_private_stock(self):
        self.assertEqual(self.replay(), Lot())
        buy = R("a", "purchase", 12, 50400)
        pickup = R("b", "collect", 10)
        state = self.replay(buy, pickup)
        self.assertEqual((state.mailbox, state.bag, state.cash_delta), (2, 10, -50400))
        for bad in [R("c", "post", 11), R("c", "collect", 3), R("c", "sale", 10, 60000)]:
            with self.assertRaises(Review):
                self.replay(buy, pickup, bad)

    def test_limits_and_unknown_receipts(self):
        buy = R("a", "purchase", 40, 168000)
        for kwargs in [dict(available=167999), dict(room=167999)]:
            with self.assertRaises(Review):
                self.replay(buy, **kwargs)
        with self.assertRaises(Review):
            self.replay(buy, R("b", "collect", 40), R("c", "post", 40, 1), available=168000)
        for bad in [R("", "purchase", 1, 4200), R("x", "purchase", 1, 4200.0),
                    R("a", "purchase", 2, 8400), R("x", "gold_change", 1, 500)]:
            with self.assertRaises(Review):
                self.replay(buy, bad)

    def test_return_repost_and_restart(self):
        rows = [R("a", "purchase", 10, 42000), R("b", "purchase", 30, 126000),
                R("c", "collect", 40), R("d", "post", 25, 300)]
        with self.assertRaises(Review):
            self.replay(*rows, R("?", "sale", 24, 148200, "d"))
        rows.append(R("e", "sale", 25, 154375, "d"))
        partial = self.replay(*rows)
        self.assertEqual((partial.realized, partial.bag * 4200), (49375, 63000))
        rows += [R("f", "post", 15, 180), R("g", "return", 15, post_key="f"),
                 R("h", "collect", 15), R("i", "post", 15, 180),
                 R("j", "sale", 15, 92625, "i")]
        with self.assertRaises(Review):
            self.replay(*rows[:-1], R("late", "sale", 15, 92625, "f"))
        for i in range(len(rows)+1):
            state = self.replay(*rows[:i])
            self.assertEqual(state, self.replay(*rows[:i], *rows[:i]))
            self.assertEqual(state.paid, state.mailbox + state.bag + state.listed + state.sold)
            self.assertEqual(state.cash_delta + (state.paid-state.sold)*4200 + state.deposit,
                             state.realized)
            self.assertEqual(self.replay(*rows[:i], *rows), self.replay(*rows))
        self.assertEqual(state, Lot(paid=40, sold=40, lost=180, cash_delta=78820, realized=78820))

    def test_manual_linen_cloth_payout(self):
        # Forever 71542, 2026-12-22. Synthetic keys for manually matched receipts.
        before, after = 999981, 999997
        deposit = 1
        rows = [R("buy", "purchase", 1, 18), R("pickup", "collect", 1),
                R("listing", "post", 1, deposit)]
        limits = dict(unit_cost=18, requested=1, available=1000000, item_room=10000)
        pending = reconcile(rows, **limits)
        self.assertEqual((pending.cash_delta, pending.realized, pending.deposit), (-19, 0, 1))
        payout = after - before
        self.assertEqual(payout, 16)
        rows.append(R("payment", "sale", 1, payout - deposit, "listing"))
        closed = reconcile(rows, **limits)
        self.assertEqual(closed.cash_delta - pending.cash_delta, payout)
        self.assertEqual(closed, Lot(paid=1, sold=1, realized=-3, cash_delta=-3))
        self.assertEqual(reconcile(rows + rows, **limits), closed)

    def test_two_unit_linen_cloth_payout(self):
        # Forever 71619, 2026-12-23. Synthetic keys for one confirmed sale.
        before, after = 999960, 999986
        gross, deposit, fee = 26, 1, 1
        payout = after - before
        self.assertEqual(payout, gross + deposit - fee)
        limits = dict(unit_cost=18, requested=2, available=999997, item_room=10000)
        rows = [R("buy", "purchase", 2, 36), R("pickup", "collect", 2),
                R("listing", "post", 2, deposit)]
        pending = reconcile(rows, **limits)
        self.assertEqual(999997 + pending.cash_delta, before)
        payment = R("payment", "sale", 2, gross - fee, "listing")
        closed = reconcile(rows + [payment], **limits)
        self.assertEqual(closed.cash_delta - pending.cash_delta, payout)
        self.assertEqual(closed, Lot(paid=2, sold=2, realized=-11, cash_delta=-11))
        self.assertEqual(reconcile(rows + [payment, payment], **limits), closed)
