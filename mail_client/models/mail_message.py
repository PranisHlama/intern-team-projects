"""User-owned composed messages; content is stored only for this explicit compose workflow."""
from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError

from ..providers.content import plain_html


class MailClientMessage(models.Model):
    _name = 'mail_client.message'
    _description = 'Mail Client Composed Message'
    _order = 'write_date desc, id desc'
    _check_company_auto = True

    subject = fields.Char(required=True, size=998)
    recipient = fields.Char(string='To', required=True, size=4096)
    account_id = fields.Many2one('mail_client.account', string='From', required=True, ondelete='restrict',
                                 domain="[('owner_id', '=', owner_id), ('company_id', '=', company_id), ('connection_state', '=', 'connected')]")
    reply_to_id = fields.Char(readonly=True, copy=False)
    body_arch = fields.Html(string='Body', sanitize='email_outgoing', sanitize_output_method='html')
    body_html = fields.Html(string='Email body', sanitize='email_outgoing', sanitize_output_method='html')
    state = fields.Selection([('draft', 'Draft'), ('sent', 'Sent')], default='draft', required=True, readonly=True)
    owner_id = fields.Many2one('res.users', required=True, default=lambda self: self.env.user, index=True,
                               ondelete='cascade', readonly=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company,
                                 index=True, readonly=True)
    sent_at = fields.Datetime(readonly=True, copy=False)
    # The Email Marketing widget expects these record fields for its theme/template UI.
    is_template = fields.Boolean(default=False)
    mailing_model_id = fields.Many2one('ir.model', default=lambda self: self.env.ref('mass_mailing.model_mailing_list', raise_if_not_found=False))
    mailing_model_real = fields.Char(related='mailing_model_id.model', readonly=True)

    _protected = frozenset({'owner_id', 'company_id', 'state', 'sent_at', 'reply_to_id'})

    @api.model
    def default_get(self, field_names):
        values = super().default_get(field_names)
        if 'account_id' in field_names and not values.get('account_id'):
            accounts = self.env['mail_client.account'].search([
                ('owner_id', '=', self.env.uid), ('company_id', '=', values.get('company_id', self.env.company.id)),
                ('connection_state', '=', 'connected'), ('active', '=', True),
            ])
            account = next((item for item in accounts if item.provider != 'pop3' or item._pop3_has_smtp_config()), False)
            if account:
                values['account_id'] = account.id
        return values

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        for original in vals_list:
            vals = dict(original)
            if self._protected.intersection(vals) or vals.get('is_template'):
                raise AccessError(_('Message ownership and status are managed by the server.'))
            vals['is_template'] = False
            vals['mailing_model_id'] = self.env.ref('mass_mailing.model_mailing_list').id
            if not self.env.su and vals.get('owner_id', self.env.uid) != self.env.uid:
                raise AccessError(_('You may create messages only for yourself.'))
            vals['owner_id'] = self.env.uid
            vals.setdefault('company_id', self.env.company.id)
            if not self.env.su and vals['company_id'] not in self.env.companies.ids:
                raise AccessError(_('Select an allowed company.'))
            vals['state'] = 'draft'
            reply_to_id = vals.get('reply_to_id')
            if reply_to_id is not None and (not isinstance(reply_to_id, str) or not reply_to_id or len(reply_to_id) > 2048):
                raise ValidationError(_('Invalid reply message identifier.'))
            prepared.append(vals)
        messages = super().create(prepared)
        for message in messages:
            if message.account_id:
                message._validate_account(message.account_id.id)
        return messages

    def write(self, vals):
        if self._protected.intersection(vals) or {'is_template', 'mailing_model_id'}.intersection(vals):
            raise AccessError(_('Message ownership and status are managed by the server.'))
        if any(message.state != 'draft' for message in self):
            raise UserError(_('Sent messages cannot be edited.'))
        if 'account_id' in vals:
            for message in self:
                message._validate_account(vals['account_id'])
        return super().write(vals)

    def copy(self, default=None):
        raise UserError(_('Create a new message instead of duplicating a sent message.'))

    @api.constrains('subject', 'recipient', 'body_arch', 'body_html', 'account_id')
    def _check_message(self):
        for message in self:
            if not message.subject or not message.subject.strip():
                raise ValidationError(_('Enter a subject.'))
            if '\r' in message.subject or '\n' in message.subject:
                raise ValidationError(_('The subject cannot contain line breaks.'))
            if not message.recipient or not message.recipient.strip():
                raise ValidationError(_('Enter at least one recipient.'))
            if len(message.body_arch or '') > 1_000_000 or len(message.body_html or '') > 1_000_000:
                raise ValidationError(_('The email body is too large.'))
            message._validate_account(message.account_id.id)

    def _check_owner(self):
        self.ensure_one()
        self.check_access('read')
        if not self.exists() or self.owner_id.id != self.env.uid:
            raise AccessError(_('You may operate only your own composed messages.'))

    def _validate_account(self, account_id):
        self.ensure_one()
        account = self.env['mail_client.account'].browse(account_id).exists()
        if not account:
            raise ValidationError(_('Choose a connected sending account.'))
        account._require_owner()
        if account.company_id != self.company_id or account.owner_id != self.owner_id:
            raise AccessError(_('The sending account must belong to you and the selected company.'))
        if account.connection_state != 'connected':
            raise UserError(_('Connect this sending account before using it.'))
        can_send = account.provider != 'pop3' or account._pop3_has_smtp_config()
        if not can_send:
            raise UserError(_('This POP3 account has no SMTP sending configuration.'))
        return account

    @api.model
    def action_create_reply(self, account_id, message_id):
        account = self.env['mail_client.account'].browse(account_id).exists()
        if not account:
            raise ValidationError(_('Choose a connected sending account.'))
        account._require_owner()
        if account.connection_state != 'connected' or (account.provider == 'pop3' and not account._pop3_has_smtp_config()):
            raise UserError(_('Choose a connected account that can send replies.'))
        if not isinstance(message_id, str) or not message_id or len(message_id) > 2048:
            raise ValidationError(_('Invalid message identifier.'))
        original = account._invoke_provider('get_message', message_id=message_id)
        recipient = original.get('replyTo') or original.get('sender')
        if not recipient:
            raise UserError(_('Could not determine the reply recipient.'))
        subject = original.get('subject') or ''
        if not subject.lower().startswith('re:'):
            subject = 'Re: ' + subject
        values = {
            'subject': subject[:998], 'recipient': recipient[:4096], 'account_id': account.id,
        }
        message = self.with_company(account.company_id).create(values)
        super(MailClientMessage, message.sudo()).write({'reply_to_id': message_id})
        return {'type': 'ir.actions.act_window', 'name': _('Reply'), 'res_model': 'mail_client.message',
                'res_id': message.id, 'views': [(False, 'form')], 'target': 'current'}

    def action_send(self):
        self.ensure_one()
        self._check_owner()
        if self.state != 'draft':
            raise UserError(_('This message has already been sent.'))
        account = self._validate_account(self.account_id.id)
        html_body = self.body_html or self.body_arch or ''
        plain_body = plain_html(html_body)
        if not plain_body.strip():
            raise ValidationError(_('Add some content to the message before sending.'))
        payload = {
            'to': self.recipient,
            'subject': self.subject,
            'body': plain_body,
            'html_body': html_body,
        }
        if account.provider == 'pop3':
            result = account._invoke_provider('send_message', draft=payload, reply_to_id=self.reply_to_id or None)
        else:
            provider_draft = account._invoke_provider('save_draft', draft=payload, reply_to_id=self.reply_to_id or None)
            result = account._invoke_provider('send_draft', draft_id=provider_draft['id'])
        super(MailClientMessage, self.sudo()).write({'state': 'sent', 'sent_at': fields.Datetime.now()})
        message = _('The provider accepted the email. Check its Sent folder for confirmation.')
        if account.provider == 'pop3':
            message = _('SMTP accepted %(accepted)s recipient(s) and rejected %(rejected)s. Delivery is not guaranteed.',
                        accepted=result['accepted_count'], rejected=result['refused_count'])
        return {'type': 'ir.actions.client', 'tag': 'display_notification',
                'params': {'title': _('Email submitted'), 'message': message, 'type': 'success', 'sticky': True}}
