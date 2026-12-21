from odoo import models, fields, api, _
from odoo.exceptions import UserError


class EosMeeting(models.Model):
    _name = 'eos.meeting'
    _description = 'EOS Level 10 Meeting'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'meeting_date desc'

    name = fields.Char(
        required=True,
        tracking=True
    )

    team_id = fields.Many2one(
        'eos.team',
        required=True,
        ondelete='cascade'
    )

    meeting_date = fields.Datetime(
        default=fields.Datetime.now,
        required=True
    )

    calendar_event_id = fields.Many2one(
        'calendar.event',
        string='Calendar Event',
        readonly=True,
        copy=False,
        ondelete='set null',
    )

    conference_url = fields.Char(
        string='Meeting Link',
        related='calendar_event_id.videocall_location',
        readonly=True,
    )

    meeting_type = fields.Selection([
        ('weekly', 'Weekly Level 10'),
        ('quarterly', 'Quarterly'),
        ('annual', 'Annual'),
    ], default='weekly', required=True)

    facilitator_id = fields.Many2one(
        'res.users',
        string='Facilitator'
    )

    attendee_ids = fields.Many2many(
        'res.users',
        string='Attendees'
    )

    attended_user_ids = fields.Many2many(
        'res.users',
        'eos_meeting_attended_user_rel',
        'meeting_id',
        'user_id',
        string='Actual Attendees',
        readonly=True,
    )

    state = fields.Selection([
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('done', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], default='draft', tracking=True)

    rating = fields.Integer(
        string='Meeting Rating',
        tracking=True
    )

    recap = fields.Html(string='Meeting Recap')

    section_ids = fields.One2many(
        'eos.meeting.section',
        'meeting_id',
        string='Agenda'
    )

    started_at = fields.Datetime(readonly=True)
    ended_at = fields.Datetime(readonly=True)
    duration_minutes = fields.Integer(
        string='Meeting Duration (Minutes)',
        compute='_compute_duration',
        store=True,
    )

    @api.depends('started_at', 'ended_at')
    def _compute_duration(self):
        for meeting in self:
            if meeting.started_at and meeting.ended_at:
                delta = meeting.ended_at - meeting.started_at
                meeting.duration_minutes = max(
                    0, int(delta.total_seconds() // 60)
                )
            else:
                meeting.duration_minutes = 0

    def action_generate_meeting_link(self):
        self.ensure_one()

        event = self.calendar_event_id

        if not event:
            start_datetime = self.meeting_date
            stop_datetime = fields.Datetime.add(
                start_datetime,
                hours=1,
            )

            partners = self.attendee_ids.mapped('partner_id')

            if self.facilitator_id:
                partners |= self.facilitator_id.partner_id

            event = self.env['calendar.event'].create({
                'name': self.name,
                'start': start_datetime,
                'stop': stop_datetime,
                'user_id': (
                    self.facilitator_id.id
                    if self.facilitator_id
                    else self.env.user.id
                ),
                'partner_ids': [(6, 0, partners.ids)],
            })

            self.calendar_event_id = event.id

        if not event.videocall_channel_id:
            event._create_videocall_channel()

        meeting_url = (
            event.videocall_location
            or event.videocall_channel_id.invitation_url
        )

        if not meeting_url:
            raise UserError(
                _('Unable to generate the meeting link. '
                  'Please check the Odoo Calendar configuration.')
            )

        return {
            'type': 'ir.actions.act_url',
            'url': meeting_url,
            'target': 'new',
        }

    def action_join_meeting(self):
        self.ensure_one()

        if not self.calendar_event_id:
            raise UserError(
                _('Please generate the meeting link first.')
            )

        event = self.calendar_event_id

        if not event.videocall_channel_id:
            event._create_videocall_channel()

        meeting_url = (
            event.videocall_location
            or event.videocall_channel_id.invitation_url
        )

        if not meeting_url:
            raise UserError(_('Meeting link is not available.'))

        return {
            'type': 'ir.actions.act_url',
            'url': meeting_url,
            'target': 'new',
        }

    def action_open_calendar_event(self):
        self.ensure_one()

        if not self.calendar_event_id:
            raise UserError(
                _('No Calendar event is linked to this meeting.')
            )

        return {
            'type': 'ir.actions.act_window',
            'name': _('Calendar Event'),
            'res_model': 'calendar.event',
            'res_id': self.calendar_event_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_start(self):
        for meeting in self:
            if meeting.state != 'draft':
                raise UserError(_('Only draft meetings can be started.'))

            meeting.write({
                'state': 'in_progress',
                'started_at': fields.Datetime.now(),
                'ended_at': False,
            })

    def action_conclude(self):
        for meeting in self:
            if meeting.state != 'in_progress':
                raise UserError(
                    _('Only meetings in progress can be concluded.')
                )

            if not meeting.started_at:
                raise UserError(_('Meeting start time is missing.'))

            if not 1 <= meeting.rating <= 10:
                raise UserError(
                    _('Meeting rating must be between 1 and 10.')
                )

            meeting.write({
                'state': 'done',
                'ended_at': fields.Datetime.now(),
                'attended_user_ids': [
                    (6, 0, meeting.attendee_ids.ids)
                ],
            })


class EosMeetingSection(models.Model):
    _name = 'eos.meeting.section'
    _description = 'Meeting Agenda Section'
    _order = 'sequence'

    name = fields.Char(required=True)

    meeting_id = fields.Many2one(
        'eos.meeting',
        required=True,
        ondelete='cascade'
    )

    sequence = fields.Integer(default=10)

    planned_minutes = fields.Integer(default=5)

    state = fields.Selection([
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
    ], default='pending')