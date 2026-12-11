
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class EosAccountabilitySeat(models.Model):
    _name = 'eos.accountability.seat'
    _description = 'EOS Accountability Seat'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'sequence, id'

    _parent_name = 'parent_seat_id'
    _parent_store = True

    name = fields.Char(
        string='Seat Name',
        required=True,
        tracking=True
    )

    sequence = fields.Integer(
        string='Sequence',
        default=10
    )

    employee_id = fields.Many2one(
        'hr.employee',
        string='Assigned Employee',
        tracking=True,
        ondelete='set null'
    )

    parent_seat_id = fields.Many2one(
        'eos.accountability.seat',
        string='Reports To',
        index=True,
        ondelete='restrict',
        tracking=True
    )

    parent_path = fields.Char(index=True)

    child_seat_ids = fields.One2many(
        'eos.accountability.seat',
        'parent_seat_id',
        string='Direct Reports'
    )

    team_id = fields.Many2one(
        'eos.team',
        string='EOS Team'
    )

    role_description = fields.Text(
        string='Roles and Responsibilities'
    )

    core_functions = fields.Text(
        string='Core Functions'
    )

    measurables = fields.Text(
        string='Measurables'
    )

    is_vacant = fields.Boolean(
        string='Vacant Seat',
        compute='_compute_is_vacant',
        store=True
    )

    active = fields.Boolean(
        string='Active',
        default=True
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company
    )

    @api.depends('employee_id')
    def _compute_is_vacant(self):
        for record in self:
            record.is_vacant = not bool(record.employee_id)

    @api.constrains('parent_seat_id')
    def _check_parent_seat(self):
        for record in self:
            parent = record.parent_seat_id

            if parent == record:
                raise ValidationError(
                    _("A seat cannot report to itself.")
                )

            current = parent
            while current:
                if current == record:
                    raise ValidationError(
                        _("Circular reporting relationships are not allowed.")
                    )
                current = current.parent_seat_id

    @api.constrains('company_id', 'parent_seat_id')
    def _check_parent_company(self):
        for record in self:
            if (
                record.parent_seat_id
                and record.parent_seat_id.company_id != record.company_id
            ):
                raise ValidationError(
                    _("Parent and child seats must belong to the same company.")
                )
