from odoo import models, fields, api, _


class VerifyCustomerWizard(models.TransientModel):
    _name = 'cafe.verify.customer.wizard'
    _description = 'Verify Customer Wizard'

    partner_id = fields.Many2one('res.partner', string='Customer', required=True)
    membership_type = fields.Selection([
        ('regular', 'Regular'),
        ('student', 'Student'),
        ('corporate', 'Corporate'),
    ], string='Membership Type', required=True)
    verification_status = fields.Selection([
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ], string='Verification Status', required=True)
    verification_date = fields.Date(string='Verification Date', default=fields.Date.today)
    verification_expiry_date = fields.Date(string='Verification Expiry Date')
    verification_reference = fields.Char(string='Verification Reference')
    remarks = fields.Text(string='Remarks')

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        if self.partner_id:
            self.membership_type = self.partner_id.membership_type
            self.verification_status = self.partner_id.verification_status
            self.verification_date = self.partner_id.verification_date
            self.verification_expiry_date = self.partner_id.verification_expiry_date
            self.verification_reference = self.partner_id.verification_reference

    def action_verify(self):
        self.ensure_one()
        self.partner_id.write({
            'membership_type': self.membership_type,
            'verification_status': self.verification_status,
            'verification_date': self.verification_date,
            'verification_expiry_date': self.verification_expiry_date,
            'verification_reference': self.verification_reference,
            'verified_by': self.env.user.id,
            'verification_remarks': self.remarks,
        })
        return {'type': 'ir.actions.act_window_close'}