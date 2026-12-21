# Cafe Promotion Verification

Odoo 20 custom module for configurable time-based promotions and customer membership verification in multi-branch café POS systems.

## Features

### Time-Based Promotions
- Create promotions with date ranges, time windows, and minimum order amounts
- Support for recurring patterns: Morning Coffee Deal (before 10 AM), Happy Hour (3-5 PM)
- Multi-branch isolation: promotions apply only to selected POS configurations
- Automatic application at POS when conditions are met
- Server-side discount validation

### Customer Membership Verification
- Three membership types: Regular, Student, Corporate
- Verification workflow: Pending → Verified → Expired/Rejected
- Student discount: 10% (verified, non-expired)
- Corporate discount: 15% (verified, non-expired)
- Role-based access control for verification permissions
- Complete audit history of all verification changes

### Discount Conflict Resolution
- Mutually exclusive: only one discount applies per order
- Highest discount percentage wins
- Tie-breaker: promotion priority, then promotion ID (earlier created)
- Works across both time-based and membership discounts

### POS Integration
- Real-time promotion eligibility evaluation
- Customer verification status display
- Applied promotion display in order screen and receipt
- Automatic recalculation on customer/order changes

## Installation

1. Copy to Odoo addons path
2. Update Apps List
3. Install "Cafe Promotion Verification"

## Dependencies

- `base`
- `point_of_sale`
- `pos_ui`
- `mail`

## Configuration

See [QUICKSTART.md](quickstart.md) for detailed setup instructions.

## Testing

Run tests with:
```bash
odoo-bin --test-enable -d your_database -i cafe_promotion_verification --stop-after-init
```

## License

LGPL-3