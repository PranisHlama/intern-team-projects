# Cafe Loyalty and Gift Cards

This addon provides shared customer point accounts, calendar-year membership
tiers, a POS order earning/refund ledger, and gift card balances.

## Rules

- Bronze: 1 point per NPR 100; Silver: 2; Gold: 3; Platinum: 5.
- Annual eligible spend uses the calendar year in the Odoo server timezone.
- Points are rounded down per POS order line. Product templates may be excluded.
- One point is worth NPR 1. Negative balances are allowed, but redemptions are
  rejected until future earnings recover the balance.
- Gift card codes are unique; redemptions are locked and idempotent per order.

## POS metadata

The POS order payload may include a `cafe_loyalty` object (at its root or under
`data`) when it is synchronized:

```json
{
  "cafe_loyalty": {
    "points_redeemed": 100,
    "gift_card": {
      "code": "CAFE-0123456789AB",
      "amount": 25
    }
  }
}
```

Server-side order processing validates and records these redemptions. This
addon does not yet add POS checkout controls for entering the redemption
amount or gift card code; a POS frontend integration must populate the payload.
