"""Offline reconciliation of one homogeneous lot. No client or paper DB writes."""
from dataclasses import dataclass


class Review(ValueError):
    """Stop when evidence is ambiguous. Never infer ownership from bag counts."""


@dataclass(frozen=True)
class Receipt:
    key: str
    event: str
    units: int
    copper: int = 0
    post_key: str = ""


@dataclass
class Lot:
    paid: int = 0
    mailbox: int = 0
    bag: int = 0
    listed: int = 0
    sold: int = 0
    deposit: int = 0
    lost: int = 0
    cash_delta: int = 0
    realized: int = 0


def reconcile(receipts, *, unit_cost, requested, available, item_room):
    """Replay confirmed receipts in order for one item, variant, price and owner.

    available is spendable copper after reserves and outstanding commitments.
    item_room is the remaining purchase limit at the start of this lot.
    Only one auction at a time. Sale cash excludes the refunded deposit
    and already includes the fee. Each sale or return closes one entire posted stack.
    """
    if any(type(x) is not int or x < 0 for x in
           (unit_cost, requested, available, item_room)) or not unit_cost or not requested:
        raise Review("Invalid purchase limits")
    lot = Lot()
    seen = {}
    active = None
    buying = True
    for r in receipts:
        if not isinstance(r, Receipt) or not isinstance(r.key, str) or not r.key.strip():
            raise Review("Missing receipt identity")
        n, amount = r.units, r.copper
        if type(n) is not int or n <= 0 or type(amount) is not int or amount < 0:
            raise Review("Invalid quantity or copper")
        if r.key in seen:
            if seen[r.key] != r:
                raise Review("Conflicting receipt")
            continue
        seen[r.key] = r
        if r.event in ("sale", "return"):
            if not active or r.post_key != active:
                raise Review("Settlement does not match the active auction")
            active = None
        elif r.post_key:
            raise Review("Unexpected auction reference")
        if r.event == "purchase":
            if (not buying or lot.paid + n > requested or amount != n * unit_cost
                    or (lot.paid + n) * unit_cost > min(available, item_room)):
                raise Review("Purchase outside confirmed lot")
            lot.paid += n
            lot.mailbox += n
            lot.cash_delta -= amount
            continue
        buying = False
        if r.event == "collect" and n <= lot.mailbox and amount == 0:
            lot.mailbox -= n
            lot.bag += n
        elif r.event == "post" and not lot.listed and n <= lot.bag:
            if amount > available + lot.cash_delta:
                raise Review("Deposit would use reserve")
            lot.bag -= n
            active = r.key
            lot.listed = n
            lot.deposit = amount
            lot.cash_delta -= amount
        elif r.event == "return" and n == lot.listed and amount == 0:
            lot.mailbox += n
            lot.listed = 0
            lot.lost += lot.deposit
            lot.realized -= lot.deposit
            lot.deposit = 0
        elif r.event == "sale" and n == lot.listed and amount > 0:
            lot.sold += n
            lot.listed = 0
            lot.cash_delta += amount + lot.deposit
            lot.realized += amount - n * unit_cost
            lot.deposit = 0
        else:
            raise Review("Unmatched receipt or ambiguous settlement")
    return lot
