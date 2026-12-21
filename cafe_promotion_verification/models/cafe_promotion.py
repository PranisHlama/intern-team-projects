from odoo import models, fields, api, _


class CafePromotion(models.Model):
    _name = 'cafe.promotion'
    _description = 'Cafe Time-Based Promotion'
    _order = 'priority, id'

    name = fields.Char(string='Promotion Name', required=True)
    discount_percentage = fields.Float(
        string='Discount Percentage',
        required=True,
        help='Discount percentage to apply (0-100)'
    )
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    start_time = fields.Float(
        string='Start Time',
        required=True,
        help='Start time in 24h format (e.g., 6.0 for 6:00 AM, 15.5 for 3:30 PM)'
    )
    end_time = fields.Float(
        string='End Time',
        required=True,
        help='End time in 24h format (e.g., 10.0 for 10:00 AM, 17.0 for 5:00 PM)'
    )
    pos_config_ids = fields.Many2many(
        'pos.config',
        'cafe_promotion_pos_config_rel',
        'promotion_id',
        'config_id',
        string='Applicable POS Configurations',
        help='Select the POS configurations (branches) where this promotion applies'
    )
    minimum_amount = fields.Float(
        string='Minimum Order Amount',
        default=0.0,
        help='Minimum order amount required for promotion eligibility'
    )
    active = fields.Boolean(string='Active', default=True)
    priority = fields.Integer(
        string='Priority',
        default=10,
        help='Higher priority promotions are preferred when discounts are equal'
    )

    @api.constrains('discount_percentage')
    def _check_discount_percentage(self):
        for record in self:
            if record.discount_percentage < 0 or record.discount_percentage > 100:
                raise models.ValidationError(_('Discount percentage must be between 0 and 100.'))

    @api.constrains('start_time', 'end_time')
    def _check_time_range(self):
        for record in self:
            if record.start_time >= record.end_time:
                raise models.ValidationError(_('Start time must be before end time.'))

    @api.constrains('start_date', 'end_date')
    def _check_date_range(self):
        for record in self:
            if record.start_date and record.end_date and record.start_date > record.end_date:
                raise models.ValidationError(_('Start date must be before or equal to end date.'))

    def is_active_on_date(self, check_date):
        """Check if promotion is active on a given date."""
        self.ensure_one()
        if not self.active:
            return False
        if self.start_date and check_date < self.start_date:
            return False
        if self.end_date and check_date > self.end_date:
            return False
        return True

    def is_time_valid(self, check_time):
        """Check if promotion time window includes the given time."""
        self.ensure_one()
        return self.start_time <= check_time < self.end_time

    def is_branch_applicable(self, pos_config_id):
        """Check if promotion applies to the given POS configuration."""
        self.ensure_one()
        if not self.pos_config_ids:
            return True
        return pos_config_id in self.pos_config_ids.ids

    def is_amount_eligible(self, amount):
        """Check if order amount meets minimum requirement."""
        self.ensure_one()
        return amount >= self.minimum_amount