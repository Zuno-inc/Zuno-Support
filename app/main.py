import logging
import mimetypes
import os
import secrets
import smtplib
from email.message import EmailMessage
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("zuno-support")

app = FastAPI(
    title="Zuno Support",
    description="Voice-message intake webhook for Zuno Support.",
    version="0.1.0",
)

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".ogg", ".m4a", ".webm"}
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "15")) * 1024 * 1024


@app.get("/")
async def root():
    return {
        "service": "Zuno Support",
        "status": "online",
        "health": "/health",
        "voice_message_endpoint": "/api/voice-message",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


def send_recording_email(
    audio_bytes: bytes,
    filename: str,
    content_type: str,
    caller: str,
    call_id: str,
) -> None:
    gmail_address = os.getenv("GMAIL_ADDRESS", "").strip()
    app_password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")
    support_email = os.getenv("SUPPORT_EMAIL", "").strip()
    from_name = os.getenv("MAIL_FROM_NAME", "Zuno Support").strip()

    missing = [
        name for name, value in (
            ("GMAIL_ADDRESS", gmail_address),
            ("GMAIL_APP_PASSWORD", app_password),
            ("SUPPORT_EMAIL", support_email),
        ) if not value
    ]
    if missing:
        raise RuntimeError("Email configuration is incomplete: " + ", ".join(missing))

    message = EmailMessage()
    message["Subject"] = f"Zuno Support — voice message from {caller or 'unknown caller'}"
    message["From"] = f"{from_name} <{gmail_address}>"
    message["To"] = support_email
    message.set_content(
        "A new voice message was received by Zuno Support.\n\n"
        f"Caller: {caller or 'Not provided'}\n"
        f"Call ID: {call_id or 'Not provided'}\n"
        f"Recording: {filename}\n\n"
        "Please handle this recording according to Zuno's support and data-retention procedures."
    )
    message.add_attachment(
        audio_bytes,
        maintype=content_type.split("/", 1)[0],
        subtype=content_type.split("/", 1)[1] if "/" in content_type else "octet-stream",
        filename=filename,
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=25) as smtp:
        smtp.login(gmail_address, app_password)
        smtp.send_message(message)


@app.post("/api/voice-message")
async def receive_voice_message(
    audio: UploadFile = File(...),
    caller: str = Form(default=""),
    call_id: str = Form(default=""),
    x_webhook_token: Optional[str] = Header(default=None, alias="X-Webhook-Token"),
):
    expected_token = os.getenv("WEBHOOK_TOKEN", "")
    if not expected_token:
        logger.error("WEBHOOK_TOKEN is not configured")
        raise HTTPException(status_code=503, detail="Service is not configured")

    if not x_webhook_token or not secrets.compare_digest(x_webhook_token, expected_token):
        raise HTTPException(status_code=401, detail="Unauthorized")

    filename = Path(audio.filename or "voice-message.wav").name
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported recording format")

    audio_bytes = await audio.read(MAX_UPLOAD_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Recording is empty")
    if len(audio_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"Recording exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")

    # Caller ID is untrusted input. Strip control characters and limit its length.
    safe_caller = "".join(ch for ch in caller if ch.isprintable())[:64]
    safe_call_id = "".join(ch for ch in call_id if ch.isalnum() or ch in "-_")[:80]
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

    try:
        send_recording_email(
            audio_bytes=audio_bytes,
            filename=filename,
            content_type=content_type,
            caller=safe_caller,
            call_id=safe_call_id,
        )
    except Exception:
        logger.exception("Could not deliver voice message by email")
        raise HTTPException(status_code=502, detail="Could not deliver the recording")

    logger.info("Voice message delivered; call_id=%s", safe_call_id or "not-provided")
    return JSONResponse({"ok": True, "message": "Voice message delivered"})
