from odoo import models, fields, api, _


class ResPartner(models.Model):
    _inherit = 'res.partner'

    membership_type = fields.Selection([
        ('regular', 'Regular'),
        ('student', 'Student'),
        ('corporate', 'Corporate'),
    ], string='Membership Type', default='regular', required=True)

    verification_status = fields.Selection([
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ], string='Verification Status', default='pending', required=True)

    verification_date = fields.Date(string='Verification Date')
    verification_expiry_date = fields.Date(string='Verification Expiry Date')
    verification_reference = fields.Char(string='Verification Reference')
    verified_by = fields.Many2one('res.users', string='Verified By', readonly=True)
    verification_log_ids = fields.One2many(
        'cafe.customer.verification.log',
        'partner_id',
        string='Verification History',
        readonly=True
    )

    is_membership_eligible = fields.Boolean(
        string='Membership Eligible',
        compute='_compute_membership_eligible',
        store=True,
        help='True if customer has verified membership that is not expired'
    )

    @api.depends('membership_type', 'verification_status', 'verification_expiry_date')
    def _compute_membership_eligible(self):
        today = fields.Date.today()
        for partner in self:
            partner.is_membership_eligible = (
                partner.membership_type in ('student', 'corporate')
                and partner.verification_status == 'verified'
                and (not partner.verification_expiry_date or partner.verification_expiry_date >= today)
            )

    @api.constrains('verification_date', 'verification_expiry_date')
    def _check_verification_dates(self):
        for partner in self:
            if partner.verification_date and partner.verification_expiry_date:
                if partner.verification_expiry_date < partner.verification_date:
                    raise models.ValidationError(
                        _('Verification expiry date must be after or equal to verification date.')
                    )

    @api.constrains('verification_reference')
    def _check_verification_reference_unique(self):
        for partner in self:
            if partner.verification_reference:
                existing = self.search([
                    ('verification_reference', '=', partner.verification_reference),
                    ('id', '!=', partner.id)
                ])
                if existing:
                    raise models.ValidationError(
                        _('Verification reference must be unique. "%s" is already used.') % partner.verification_reference
                    )

    def write(self, vals):
        # Track verification status changes for audit log
        if 'verification_status' in vals:
            for partner in self:
                if partner.verification_status != vals['verification_status']:
                    self.env['cafe.customer.verification.log'].create({
                        'partner_id': partner.id,
                        'previous_status': partner.verification_status,
                        'new_status': vals['verification_status'],
                        'verified_by': self.env.user.id,
                        'verification_date': fields.Datetime.now(),
                        'remarks': vals.get('verification_remarks', ''),
                    })
        return super().write(vals)

    def get_membership_discount(self):
        """Return membership discount percentage if eligible, else 0."""
        self.ensure_one()
        if not self.is_membership_eligible:
            return 0.0
        if self.membership_type == 'student':
            return 10.0
        elif self.membership_type == 'corporate':
            return 15.0
        return 0.0