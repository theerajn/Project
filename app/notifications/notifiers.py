"""
Notification channel abstractions.
All channels implement BaseNotifier — making it trivial to add SMS / WhatsApp.
"""

import abc
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import get_settings
from app.logger import setup_logger
from app.utils.datetime_utils import format_ist

settings = get_settings()
logger = setup_logger("notifications")


# ─────────────────────────────────────────────────────────────────────────────
# Base contract
# ─────────────────────────────────────────────────────────────────────────────

class BaseNotifier(abc.ABC):
    """Abstract base class for all notification channels."""

    @abc.abstractmethod
    async def send(
        self,
        recipient: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> bool:
        """
        Send a notification.

        Returns:
            True on success, False on failure.
        """


# ─────────────────────────────────────────────────────────────────────────────
# Email via SMTP
# ─────────────────────────────────────────────────────────────────────────────

class EmailNotifier(BaseNotifier):
    """SMTP email notifier."""

    async def send(
        self,
        recipient: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> bool:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM}>"
            msg["To"] = recipient

            msg.attach(MIMEText(body_text, "plain"))
            if body_html:
                msg.attach(MIMEText(body_html, "html"))

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.sendmail(settings.EMAIL_FROM, recipient, msg.as_string())

            logger.info("Email sent to %s | subject: %s", recipient, subject)
            return True

        except Exception as exc:
            logger.error("Failed to send email to %s: %s", recipient, exc)
            return False


# ─────────────────────────────────────────────────────────────────────────────
# SMS stub (extend with Twilio / D7 Networks, etc.)
# ─────────────────────────────────────────────────────────────────────────────

class SMSNotifier(BaseNotifier):
    """SMS notifier stub — plug in your SMS gateway here."""

    async def send(
        self,
        recipient: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> bool:
        logger.warning(
            "SMSNotifier.send called but not implemented. recipient=%s", recipient
        )
        return False


# ─────────────────────────────────────────────────────────────────────────────
# WhatsApp stub (extend with Twilio WhatsApp / Meta Cloud API, etc.)
# ─────────────────────────────────────────────────────────────────────────────

class WhatsAppNotifier(BaseNotifier):
    """WhatsApp notifier stub."""

    async def send(
        self,
        recipient: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> bool:
        logger.warning(
            "WhatsAppNotifier.send called but not implemented. recipient=%s", recipient
        )
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Factory
# ─────────────────────────────────────────────────────────────────────────────

def get_notifier(channel: str) -> BaseNotifier:
    """Return the appropriate notifier for the given channel name."""
    mapping: dict[str, BaseNotifier] = {
        "email": EmailNotifier(),
        "sms": SMSNotifier(),
        "whatsapp": WhatsAppNotifier(),
    }
    notifier = mapping.get(channel.lower())
    if notifier is None:
        raise ValueError(f"Unknown notification channel: {channel}")
    return notifier


# ─────────────────────────────────────────────────────────────────────────────
# Message builder
# ─────────────────────────────────────────────────────────────────────────────

def build_reminder_message(
    offset_label: str,
    booking_open_at,
    train_number: str | None,
    train_name: str | None,
    from_station: str | None,
    to_station: str | None,
    journey_date,
) -> tuple[str, str, str]:
    """
    Build (subject, plain_text, html) for a reminder notification.
    """
    booking_open_str = format_ist(booking_open_at)
    journey_str = format_ist(journey_date, fmt="%d %b %Y")
    train_info = (
        f"{train_name} ({train_number})" if train_name and train_number
        else train_number or train_name or "your train"
    )
    route = (
        f"{from_station} → {to_station}" if from_station and to_station
        else "your route"
    )

    subject = f"⏰ IRCTC Booking Alert: Opens in {offset_label} | {train_info}"

    plain = (
        f"IRCTC Ticket Booking Reminder\n"
        f"{'=' * 40}\n\n"
        f"Train     : {train_info}\n"
        f"Route     : {route}\n"
        f"Journey   : {journey_str}\n"
        f"Booking opens at: {booking_open_str}\n\n"
        f"Hurry! IRCTC booking opens in {offset_label}.\n"
        f"Visit https://www.irctc.co.in to book your tickets.\n\n"
        f"– IRCTC Reminder System"
    )

    html = f"""
    <html><body style="font-family:Arial,sans-serif;color:#333;max-width:600px;margin:auto">
      <div style="background:#1a56db;padding:24px;border-radius:8px 8px 0 0">
        <h1 style="color:#fff;margin:0;font-size:22px">🚂 IRCTC Booking Reminder</h1>
      </div>
      <div style="border:1px solid #e2e8f0;border-top:none;padding:24px;border-radius:0 0 8px 8px">
        <p style="font-size:18px;font-weight:bold;color:#1a56db">
          ⏰ Booking opens in <span style="color:#e53e3e">{offset_label}</span>!
        </p>
        <table style="width:100%;border-collapse:collapse">
          <tr><td style="padding:8px 0;color:#666;width:40%">Train</td>
              <td style="padding:8px 0;font-weight:bold">{train_info}</td></tr>
          <tr><td style="padding:8px 0;color:#666">Route</td>
              <td style="padding:8px 0;font-weight:bold">{route}</td></tr>
          <tr><td style="padding:8px 0;color:#666">Journey Date</td>
              <td style="padding:8px 0;font-weight:bold">{journey_str}</td></tr>
          <tr><td style="padding:8px 0;color:#666">Booking Opens</td>
              <td style="padding:8px 0;font-weight:bold;color:#e53e3e">{booking_open_str}</td></tr>
        </table>
        <div style="margin-top:24px;text-align:center">
          <a href="https://www.irctc.co.in"
             style="background:#1a56db;color:#fff;padding:12px 28px;border-radius:6px;
                    text-decoration:none;font-weight:bold;font-size:16px">
            Book Now on IRCTC →
          </a>
        </div>
        <p style="margin-top:24px;font-size:12px;color:#999;text-align:center">
          You received this because you created a booking reminder.<br>
          To cancel, use the API or contact support.
        </p>
      </div>
    </body></html>
    """
    return subject, plain, html
