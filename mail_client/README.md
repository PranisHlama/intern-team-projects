# Mail Client

## Overview

Mail Client is an installable Odoo 20.0 application for viewing and sending email from the Odoo backend. It connects user-owned Gmail and Outlook accounts through OAuth, and supports mailboxes configured with POP3 for receiving and SMTP for sending.

The module provides a compact mailbox and message-composition interface inside Odoo. Mail is read from or sent through the connected provider rather than being imported as a general Odoo mailbox archive. The separate Odoo compose form stores its own draft and sent-message records.

## Key Features

- **Gmail and Outlook connections:** Connect accounts through OAuth and browse their inbox, Sent folder and drafts.
- **POP3 + SMTP accounts:** Receive messages over POP3 and send through authenticated SMTP. POP3 accounts do not provide provider drafts, a Sent folder, search or read-state synchronization.
- **Mailbox browsing:** View messages across connected accounts or select an individual mailbox. Search and unread filtering are available when supported by the provider.
- **Compose and reply:** Create and send messages, save Gmail or Outlook drafts at the provider and reply to messages. The Odoo compose form also stores its own draft and sent-message records.
- **Message display protections:** Email HTML is sanitized and displayed in an isolated reader. Remote images are blocked unless the user chooses to display them.
- **Access controls:** Mailbox operations are restricted to the account owner, and record rules scope data by allowed company. Managers can manage account metadata but do not gain access to another user's mailbox. OAuth tokens are stored in an encrypted server-side vault.
- **Sample mode:** The interface includes fictional sample mail with in-memory drafts and simulated sending. It does not send email in sample mode.

## How It Works

1. A user creates an account setup in Mail Client.
2. Gmail and Outlook accounts are authorized through the provider's OAuth flow. POP3 + SMTP account settings are checked against both mail servers before the account is connected.
3. The interface requests message lists and message content from the connected provider as needed. Messages are not bulk-imported into Odoo.
4. The user can read messages and, where supported, manage provider drafts, reply, update read status or send email.
5. The Odoo compose form records its own draft and submission status separately from provider mailbox content.

```mermaid
flowchart LR
    U[Odoo user] --> UI[Mail Client interface]
    UI --> O[Odoo account and message models]
    O -->|OAuth and mail API| G[Gmail or Outlook]
    O -->|TLS POP3| P[POP3 mailbox]
    O -->|TLS SMTP| S[SMTP server]
```

## Technology Stack

| Area | Technology |
|---|---|
| ERP platform | Odoo 20.0 |
| Backend | Python and Odoo ORM, controllers and security rules |
| Frontend | Odoo web client, OWL, JavaScript, XML templates and SCSS |
| Mail integrations | Gmail API, Microsoft Graph, POP3 over TLS and SMTP over TLS or STARTTLS |
| Python dependencies | `requests` and `cryptography` |
| Odoo dependencies | `base`, `web` and `mass_mailing` |

## Project Structure

```text
mail_client/
├── controllers/   OAuth authorization callback
├── models/        Account setup and Odoo compose-message models
├── providers/     Gmail, Outlook, POP3, SMTP and shared mail utilities
├── security/      Access groups and user/company record rules
├── static/src/    Odoo client interface assets
├── tests/         Odoo account, access-control and configuration tests
├── views/         Account, message and menu views
├── __init__.py    Module initialization
└── __manifest__.py Module metadata, dependencies and loaded assets
```

## Requirements

- An Odoo 20.0 server with the `base`, `web` and `mass_mailing` modules.
- The Python packages `requests` and `cryptography`.
- For live use, the applicable provider account and server configuration. Gmail and Outlook require OAuth application settings. POP3 + SMTP requires compatible mail servers and account credentials.

## Configuration

Configure server-side settings through environment variables available to the Odoo process. Docker Compose supports loading these through `env_file`. The module reads standard process environment variables directly, with no dotenv dependency.

Keep `/var/lib/odoo` persistent to preserve the encrypted account credential vault.

See [Configuration guide](../docs/configuration_guide.md) for required variable names, OAuth setup, deployment instructions, and troubleshooting.

## Project Status

The module is marked installable and implements live account connection and mailbox operations for Gmail, Outlook and POP3 + SMTP, subject to the capabilities of each provider. The repository also contains Odoo integration tests.

Known limitations include:

- POP3 is limited to inbox retrieval and SMTP sending. It does not support provider drafts, Sent folders, search, read-state synchronization or attachment-download actions.
- Gmail and Outlook attachment-download actions are deferred. Gmail drafts that already contain attachments cannot be edited through this client.

