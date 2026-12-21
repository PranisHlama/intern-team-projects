from odoo import models, fields, api, _


class CafeCustomerVerificationLog(models.Model):
    _name = 'cafe.customer.verification.log'
    _description = 'Customer Verification Audit Log'
    _order = 'verification_date desc, id desc'

    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
        ondelete='cascade',
        index=True
    )
    previous_status = fields.Selection([
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ], string='Previous Status', required=True)
    new_status = fields.Selection([
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ], string='New Status', required=True)
    verified_by = fields.Many2one(
        'res.users',
        string='Verified By',
        required=True,
        ondelete='restrict'
    )
    verification_date = fields.Datetime(
        string='Verification Date',
        required=True,
        default=fields.Datetime.now,
        index=True
    )
    remarks = fields.Text(string='Remarks')

    @api.model
    def create_log_entry(self, partner, previous_status, new_status, verified_by, remarks=''):
        """Create a verification log entry."""
        return self.create({
            'partner_id': partner.id,
            'previous_status': previous_status,
            'new_status': new_status,
            'verified_by': verified_by.id,
            'verification_date': fields.Datetime.now(),
            'remarks': remarks,
        })