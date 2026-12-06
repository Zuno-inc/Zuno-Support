# Asterisk connection

Asterisk is intentionally **not** bundled into the Render web service. Render web services do not provide the persistent SIP/RTP UDP networking needed for a normal PBX. Run Asterisk on a SIP-capable VPS or supported on-premises host, then point a SIP trunk/provider at it.

## Configure

1. Obtain a SIP trunk and a Russian number from a provider that can legally serve your account and location. Number rental and traffic may be chargeable.
2. Install Asterisk and configure the provider's PJSIP trunk.
3. Copy the context from `extensions.conf.example` into your dialplan.
4. Set the Asterisk service environment variables:
   - `ZUNO_WEBHOOK_URL`: your Render URL plus `/api/voice-message`
   - `ZUNO_WEBHOOK_TOKEN`: same secret as Render's `WEBHOOK_TOKEN`
5. Ensure the Asterisk service user can write to `/var/spool/asterisk/monitor` and that `curl` is installed.
6. Include the dialplan context in the inbound trunk's context.

The example filters caller ID before placing it in a shell command. Keep the webhook token URL-safe (for example, generate a 32-byte hex secret). Do not commit the real token.

## Test

Call the number from a test phone, listen to the greeting, leave a short message, and verify that the recording arrives at the configured support mailbox.

## Important

- Add a spoken notice that the caller's message will be recorded and explain the purpose of recording.
- Do not use this MVP for emergency calls.
- Restrict Asterisk management interfaces and SIP access; use strong SIP credentials and firewall rules.
- For production, add retry/queue handling so a temporary Render sleep or network failure cannot lose a message.
