import html
import logging
import smtplib
from email.message import EmailMessage

from src.utils.settings import settings

logger = logging.getLogger(__name__)


def _is_smtp_configured() -> bool:
    return bool(settings.SMTP_HOST and settings.SMTP_USERNAME and settings.SMTP_PASSWORD)


def _build_welcome_email(to_email: str, name: str, username: str) -> EmailMessage:
    safe_name = html.escape(name or username)
    safe_username = html.escape(username)
    sender = settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME

    message = EmailMessage()
    message["Subject"] = "Welcome to CVScope — Your Account Is Ready!"
    message["From"] = f"CVScope <{sender}>"
    message["To"] = to_email

    plain_text = (
        f"Hi {name or username},\n\n"
        f"Welcome to CVScope! Your new account ({username}) has been created successfully.\n\n"
        "Here is what you can do next:\n"
        "1. Upload your CV and add your skills in your Profile.\n"
        "2. Add the Target Job you want to prepare for.\n"
        "3. Start a tailored AI mock interview with voice and detailed feedback.\n\n"
        "Best of luck with your interview preparation!\n"
        "— The CVScope Team"
    )
    message.set_content(plain_text)

    html_body = f"""\
<!DOCTYPE html>
<html lang="en">
<body style="margin:0;padding:0;background:#f4f7f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#111827;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:540px;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e5e7eb;">
          <tr>
            <td style="background:#041512;padding:28px 32px;text-align:center;">
              <span style="color:#ffffff;font-size:22px;font-weight:700;letter-spacing:2px;">CV<span style="color:#10b981;">SCOPE</span></span>
            </td>
          </tr>
          <tr>
            <td style="padding:32px;">
              <h1 style="margin:0 0 12px;font-size:22px;color:#0f172a;">Welcome aboard, {safe_name}!</h1>
              <p style="margin:0 0 18px;font-size:15px;line-height:1.6;color:#475569;">
                Your CVScope account (<strong>@{safe_username}</strong>) is ready. You can now practice realistic AI mock interviews tailored to your CV and target roles.
              </p>
              <div style="background:#f0fdf9;border:1px solid #99f6e4;border-radius:12px;padding:16px 20px;margin-bottom:24px;">
                <p style="margin:0 0 8px;font-size:14px;font-weight:600;color:#0f766e;">Get started in 3 quick steps:</p>
                <p style="margin:0 0 6px;font-size:14px;color:#1e293b;">1. Upload your CV &amp; skills in your Profile.</p>
                <p style="margin:0 0 6px;font-size:14px;color:#1e293b;">2. Add a Target Job description.</p>
                <p style="margin:0;font-size:14px;color:#1e293b;">3. Launch a live AI voice or text mock interview.</p>
              </div>
              <p style="margin:0;font-size:13px;color:#64748b;">
                Best of luck preparing for your next role,<br>
                <strong>The CVScope Team</strong>
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""
    message.add_alternative(html_body, subtype="html")
    return message


def send_welcome_email(to_email: str, name: str, username: str) -> bool:
    """Send a welcome email after signup. Fails softly if SMTP is unconfigured or unavailable."""
    if not to_email:
        return False

    if not _is_smtp_configured():
        logger.warning("SMTP is not configured; skipping welcome email for %s", to_email)
        return False

    message = _build_welcome_email(to_email, name, username)

    try:
        if settings.SMTP_PORT == 465 and not settings.SMTP_USE_TLS:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(message)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(message)

        logger.info("Welcome email sent to %s", to_email)
        return True
    except Exception as error:
        logger.warning("Failed to send welcome email to %s: %s", to_email, error)
        return False
