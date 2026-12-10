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

Configure Mail Client through environment variables available to the Odoo process. The module does not parse `.env` files itself and requires no dotenv dependency. How you provide those variables depends on how Odoo is started:

- **Docker Compose:** add a host-side env file to the Odoo service with `env_file` (example below). Compose injects the values into the container; do not mount the env file into it.
- **Local development:** export the variables in the shell before starting Odoo. The exported values are inherited by that Odoo process; a separate terminal or an already-running Odoo service will not see them.
- **Long-running local/server service:** configure the variables in the service manager (for example, a systemd `EnvironmentFile`) or the deployment platform, then restart Odoo so the process receives them.

Required base settings:

| Variable | Required | Value |
|---|---:|---|
| `MC_ENCRYPTION_KEY` | Yes | Fernet key, URL-safe base64 encoding of 32 bytes. Encrypts credentials in the vault. |
| `MC_BASE_URL` | Yes | Public Odoo origin only, e.g. `https://odoo.example.com`; HTTPS required except localhost development. |
| `MC_GMAIL_CLIENT_ID` / `MC_GMAIL_CLIENT_SECRET` | For Gmail | OAuth application credentials. |
| `MC_OUTLOOK_CLIENT_ID` / `MC_OUTLOOK_CLIENT_SECRET` | For Outlook | OAuth application credentials. |
| `MC_OUTLOOK_TENANT` | No | Tenant identifier; defaults to `common`. |

Generate an encryption key with:

```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Example `secrets/odoo.env` (keep it out of Git and restrict host access):

```dotenv
MC_ENCRYPTION_KEY=<FERNET_KEY>
MC_BASE_URL=https://odoo.example.com
MC_GMAIL_CLIENT_ID=<GOOGLE_CLIENT_ID>
MC_GMAIL_CLIENT_SECRET=<GOOGLE_CLIENT_SECRET>
MC_OUTLOOK_CLIENT_ID=<MICROSOFT_CLIENT_ID>
MC_OUTLOOK_CLIENT_SECRET=<MICROSOFT_CLIENT_SECRET>
MC_OUTLOOK_TENANT=common
```

In Compose, add `env_file: ./secrets/odoo.env` to the `odoo` service. Compose resolves this path on the host relative to the Compose project/file; it injects the values into the container environment, so no env-file volume mount is needed. For example:

```yaml
services:
  odoo:
    env_file:
      - ./secrets/odoo.env
```

For a local development shell, export the variables before launching Odoo, for example `set -a; . ./secrets/odoo.env; set +a; odoo`. These shell exports last only for that shell and child processes. To keep settings available across service restarts, configure them in the service manager instead. Restart Odoo after changing environment settings.

Preserve `MC_ENCRYPTION_KEY` while encrypted credentials exist, and store secrets through your deployment platform’s secret manager in production.

The account credential vault is separate from configuration. It encrypts OAuth tokens and POP3 credentials under `/var/lib/odoo/mail-client-secrets` by default. Keep `/var/lib/odoo` persistent. The module also stores POP3 connection settings on Odoo account records, so protect the database and backups.

## 4. Email Provider Setup

### Gmail

1. In Google Cloud, enable the **Gmail API** and configure the OAuth consent/application settings required by your organization.
2. Create OAuth client credentials for a web application.
3. Register this exact authorized redirect URI, using the same origin as `MC_BASE_URL`:

   ```text
   <MC_BASE_URL>/mail/oauth/callback
   ```

   Example: `https://odoo.example.com/mail/oauth/callback`.
4. Set `MC_GMAIL_CLIENT_ID` and `MC_GMAIL_CLIENT_SECRET` in the Odoo process environment or your deployment's secret manager. Docker Compose can read them from the `odoo.env` file described above.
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
3. Set `MC_OUTLOOK_CLIENT_ID` and `MC_OUTLOOK_CLIENT_SECRET` in the Odoo process environment or your deployment's secret manager. Optionally set `MC_OUTLOOK_TENANT`; it defaults to `common`.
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
| Missing/invalid encryption key | Set `MC_ENCRYPTION_KEY` to a valid Fernet key in the environment available to the Odoo process. |
| Invalid base URL | Set `MC_BASE_URL` to the public origin only. Use HTTPS, or HTTP only for `localhost`/`127.0.0.1`. |
| OAuth client not configured | Check the provider's `client_id` and `client_secret` values in its `gmail` or `outlook` JSON section. |
| Redirect URI mismatch or OAuth failure | Confirm the provider registration exactly matches `<MC_BASE_URL>/mail/oauth/callback`. Check OAuth permissions and consent, then reconnect as the account owner. The callback displays a generic error rather than provider details. |
| POP3 connection failure | Check host, port, username, password/app password, network access and TLS certificate. Confirm POP access is enabled and the server supports UIDL. |
| SMTP authentication failure | Check SMTP host, port, TLS mode and the shared POP3/SMTP username and password. Confirm the provider permits SMTP authentication. |
| Environment variables not loaded | Check that the deployment injects the expected variables into the Odoo process. For Docker Compose, check the `env_file` path relative to the Compose file and inspect `docker compose exec odoo env` (avoid sharing output containing secrets). |
| Access denied or account not shown | Ensure the user has a Mail Client group, is signed in as the account owner and has the account's company enabled. Manager access does not grant access to another user's mailbox. |
