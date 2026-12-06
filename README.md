# Zuno Support

A small, self-hostable voice-support backend for Zuno.

## Architecture

- **Render Web Service** runs the Python/FastAPI webhook.
- **Asterisk** runs separately on a SIP-capable host (VPS or supported local server). Render is not suitable for hosting Asterisk SIP/RTP because it does not provide the required persistent UDP/RTP networking.
- Asterisk records a caller message and uploads the audio to the Python webhook.
- The Python service validates a shared secret and emails the audio attachment through Gmail SMTP.
- No Gmail password, SIP password, or API token belongs in Git.

## Current MVP

- `GET /health` health check.
- `POST /api/voice-message` accepts multipart/form-data: `audio` recording file, optional `caller`, optional `call_id`.
- Shared-secret authentication using `X-Webhook-Token`.
- Audio attachment delivered to the configured support mailbox.
- Request size and file type checks.
- No permanent recording storage in the web service.

## Deploy Python webhook to Render

1. Create a **Web Service** from this repository.
2. Runtime: Python.
3. Build command: `pip install -r requirements.txt`.
4. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Add environment variables from `.env.example` in the Render dashboard.
6. Set a long random `WEBHOOK_TOKEN`; use the same value in the Asterisk dialplan.
7. Set `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`, and `SUPPORT_EMAIL`.

Render's free web services can sleep after inactivity and have ephemeral local storage. This MVP sends recordings directly by email and does not rely on local disk persistence. A sleeping service may delay the first webhook; do not treat it as a guaranteed real-time emergency line.

## Gmail setup

Use a Google **App Password** if the Google account is eligible for it (2-Step Verification must be enabled). Do not use your normal Gmail password. Store the App Password only as the Render environment variable `GMAIL_APP_PASSWORD`.

## Asterisk

See `asterisk/README.md` and `asterisk/extensions.conf.example`.

Asterisk must run on a host that supports SIP and RTP networking. Configure a SIP trunk/number with a provider that legally provisions Russian numbers and supports your account type. Number rental and call traffic may cost money even if this Python app is free.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Fill in the values; never commit .env
uvicorn app.main:app --reload
```

## Security and privacy

- Keep the repository free of credentials and real customer recordings.
- Use HTTPS for the webhook.
- Set a strong random webhook token.
- Inform callers that their voice message is recorded and explain how recordings are used and retained.
- Email attachments are not an archival system. For production, add private object storage, retention controls, access logging, and a deletion process.
- The public repository contains examples only; do not put real phone numbers, customer data, or secrets in configuration files.

## License

MIT. See `LICENSE`.