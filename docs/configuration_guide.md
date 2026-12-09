# Mail Client Configuration Guide

## 1. Prerequisites

- **Odoo 20.0**, with `base`, `web` and `mass_mailing` installed.
- Python packages `requests` and `cryptography` installed in Odoo's Python environment.
- The Odoo server can reach the selected email provider and mail servers.
- For Gmail or Outlook, a provider OAuth application. For POP3 + SMTP, server hostnames, ports and account credentials.
- A public Odoo origin for OAuth. Use HTTPS, except HTTP is permitted for `localhost` or `127.0.0.1` during development.

## 2. Module Installation

1. Place the `mail_client` directory in an Odoo addons directory and include that directory in Odoo's addons path.
2. Install `requests` and `cryptography` in the Python environment used by Odoo. Restart Odoo if required to load the addon or dependencies.
3. As an Odoo administrator, open **Apps**, update the Apps list if needed, search for **Mail Client** and install it.
4. Give each user who needs the module the **Mail Client / User** group. The **Manager** group includes User and is assigned to the built-in administrator by default. Mailbox operations still require account ownership. Users can access only their own mail accounts and permitted companies.
5. Users manage accounts under **Mail Client → Account Setups**. Account owner, company and provider are fixed after creation.

To update the module, deploy the changed addon and upgrade Mail Client using the Odoo Apps interface or your deployment's established upgrade process. The repository does not define an Odoo service command.

## 3. Server Configuration

Set the following values for the Odoo process. They can be supplied by system environment variables, a `.env` file in the module root or a JSON file. Configure the values in one source where possible. Environment variables take precedence over `.env`, which takes precedence over JSON for the base settings.

| Name | Required | Value |
|---|---:|---|
| `MC_ENCRYPTION_KEY` | Yes | Fernet key, URL-safe base64 encoding of 32 bytes. Used by the encrypted credential vault. |
| `MC_BASE_URL` | Yes | Odoo origin only, such as `https://odoo.example.com`. No path, credentials, query or fragment. HTTPS is required except for localhost development. |
| `MC_CONFIG_FILE` | No | JSON file path. Defaults to `/var/lib/odoo/mail-client-config.json`. |

Generate a Fernet key with:

```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Keep the key secret and preserve it while encrypted credentials remain in use. Do not commit secrets or real `.env` files. Restrict access to configuration files to the Odoo service account and authorized administrators.

When using JSON, the base keys are `encryption_key` and `base_url`. OAuth sections are documented below. If `MC_CONFIG_FILE` is set, it selects the JSON path; otherwise the default path is used. The JSON file must not be a symlink and must have mode `600` (no group or other permissions).

Example `.env` entries (replace placeholders):

```dotenv
MC_ENCRYPTION_KEY=<FERNET_KEY>
MC_BASE_URL=https://odoo.example.com
```

The credential vault encrypts OAuth tokens and POP3 settings outside the addon directory. The module also stores POP3 username, password, host and port fields on the Odoo account record, so protect the Odoo database and backups as well.

## 4. Email Provider Setup

### Gmail

1. In Google Cloud, enable the **Gmail API** and configure the OAuth consent/application settings required by your organization.
2. Create OAuth client credentials for a web application.
3. Register this exact authorized redirect URI, using the same origin as `MC_BASE_URL`:

   ```text
   <MC_BASE_URL>/mail/oauth/callback
   ```

   Example: `https://odoo.example.com/mail/oauth/callback`.
4. Provide the client credentials using environment variables or the selected configuration source:

   ```text
   MC_GMAIL_CLIENT_ID=<GOOGLE_CLIENT_ID>
   MC_GMAIL_CLIENT_SECRET=<GOOGLE_CLIENT_SECRET>
   ```

   In JSON, place those exact keys in the `gmail` object, alongside the base keys:

   ```json
   {
     "encryption_key": "<FERNET_KEY>",
     "base_url": "https://odoo.example.com",
     "gmail": {
       "MC_GMAIL_CLIENT_ID": "<GOOGLE_CLIENT_ID>",
       "MC_GMAIL_CLIENT_SECRET": "<GOOGLE_CLIENT_SECRET>"
     }
   }
   ```
5. As the intended mailbox owner, open **Mail Client → Account Setups**, create an account with provider **Gmail**, then select **Connect / Reconnect**. Sign in to the intended Google account and approve access.

The requested scope is `https://www.googleapis.com/auth/gmail.modify`. The authorization request also asks for offline access and account selection/consent. Register the callback exactly, including scheme, hostname and port.

### Outlook

1. Register an application in Microsoft Entra ID for the required tenant. Configure a web redirect URI:

   ```text
   <MC_BASE_URL>/mail/oauth/callback
   ```

   Example: `https://odoo.example.com/mail/oauth/callback`.
2. Create a client secret and enable the delegated Microsoft Graph permissions requested by the module:
   - `offline_access`
   - `User.Read`
   - `Mail.ReadWrite`
   - `Mail.Send`
3. Provide the client ID, secret and, if needed, tenant identifier:

   ```text
   MC_OUTLOOK_CLIENT_ID=<MICROSOFT_CLIENT_ID>
   MC_OUTLOOK_CLIENT_SECRET=<MICROSOFT_CLIENT_SECRET>
   MC_OUTLOOK_TENANT=<TENANT_ID>
   ```

   `MC_OUTLOOK_TENANT` defaults to `common`. In JSON, put these exact keys inside an `outlook` object, alongside `encryption_key` and `base_url`.
4. As the intended mailbox owner, create an account with provider **Outlook** under **Mail Client → Account Setups**, then select **Connect / Reconnect** and complete Microsoft sign-in and consent.

### POP3 + SMTP

1. Open **Mail Client → Account Setups** and create an account with provider **POP3 + SMTP**.
2. Enter the mailbox email and password or app password. Enter the login username, or leave it blank to use the email address.
3. Expand **Server settings** and enter the POP3 host and port, SMTP host and port, and SMTP security mode. Use values provided by your mail provider.
4. Select **Save account setup**. The module checks both POP3 and SMTP connections before marking the account connected.

The form defaults to POP3 `pop.gmail.com:995` and SMTP `smtp.gmail.com:465` with **Implicit TLS**. These are defaults only. POP3 always uses implicit TLS. SMTP supports **Implicit TLS** or **STARTTLS**. The same username and password are used for both services, and TLS certificates are verified. The POP3 server must support UIDL. Account setup requires the server encryption key described above.

## 5. Verification and Troubleshooting

### Verify connections

- **Gmail or Outlook:** Confirm the account shows **Connected**. Open **Mail Client → Inbox**, select the mailbox and choose **Refresh mail**. Open a message to confirm it loads.
- **POP3 + SMTP:** A successful save checks both services. Refresh the account's Inbox; an empty mailbox can show no messages.
- **SMTP delivery:** The connection check does not send a test email. Use **Compose** to send a real message to an address you control and confirm receipt. SMTP acceptance does not guarantee delivery. If the result is uncertain, check delivery before retrying; the module does not automatically retry.

### Troubleshooting

| Problem | Checks |
|---|---|
| Missing/invalid encryption key | Set `MC_ENCRYPTION_KEY` to a valid Fernet key. Ensure it is available to the Odoo process. |
| Invalid base URL | Set `MC_BASE_URL` to the public origin only. Use HTTPS, or HTTP only for `localhost`/`127.0.0.1`. |
| OAuth client not configured | Check the provider's client ID and secret in the source Odoo is using. For JSON, use exact `MC_...` keys under `gmail` or `outlook`. |
| Redirect URI mismatch or OAuth failure | Confirm the provider registration exactly matches `<MC_BASE_URL>/mail/oauth/callback`. Check OAuth permissions and consent, then reconnect as the account owner. The callback displays a generic error rather than provider details. |
| POP3 connection failure | Check host, port, username, password/app password, network access and TLS certificate. Confirm POP access is enabled and the server supports UIDL. |
| SMTP authentication failure | Check SMTP host, port, TLS mode and the shared POP3/SMTP username and password. Confirm the provider permits SMTP authentication. |
| JSON file not loaded | Check `MC_CONFIG_FILE`, JSON syntax, keys and file permissions. The file must not be a symlink and must have mode `600`. |
| Access denied or account not shown | Ensure the user has a Mail Client group, is signed in as the account owner and has the account's company enabled. Manager access does not grant access to another user's mailbox. |
