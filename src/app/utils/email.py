import logging
from email.message import EmailMessage

import aiosmtplib

from app.config.settings import settings

logger = logging.getLogger(__name__)


class EmailService:
    """
    Send emials using smtp
    """

    def __init__(self):
        self._host = settings.SMTP_HOST
        self._port = settings.SMTP_PORT
        self._username = settings.SMTP_USERNAME
        self._password = settings.SMTP_PASSWORD
        self._from_email = settings.SMTP_FROM_EMAIL
        self._from_name = settings.SMTP_FROM_NAME
        self._use_tls = settings.SMTP_USE_TLS

    async def send_email(self, to_email: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = f"{self._from_name} <{self._from_email}>"
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(body)

        try:
            await aiosmtplib.send(
                message,
                hostname=self._host,
                port=self._port,
                username=self._username,
                password=self._password,
                start_tls=self._use_tls,
            )
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")

    async def send_otp_email(self, to_email: str, otp_code: str) -> None:
        subject = f"{self._from_name} — Your verification code"
        body = (
            f"Your verification code is: {otp_code}\n\n"
            f"This code expires in {settings.OTP_EXPIRE_MINUTES} minutes.\n"
            f"If you didn't request this, you can safely ignore this email."
        )
        await self.send_email(to_email, subject, body)


    async def send_project_invite_email(self, to_email: str, project_name: str, role: str) -> None:
        subject = f"{self._from_name} — You've been added to a project"
        body = (
            f"You've been added to the project \"{project_name}\" as a {role}.\n\n"
            f"Log in to your account to view the project and get started."
        )
        await self.send_email(to_email, subject, body)

    async def send_external_invite_email(self, to_email: str, project_name: str) -> None:
        subject = f"{self._from_name} — You've been invited to a project"
        body = (
            f"You've been invited to view the project \"{project_name}\" on {self._from_name}.\n\n"
            f"To set up your account password, use the 'Forgot Password' option on the login "
            f"page with this email address."
        )
        await self.send_email(to_email, subject, body)