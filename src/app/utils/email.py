class EmailService:
    """Stub for now — prints instead of sending. Swap the body of send_otp_email
    for a real SMTP/provider call later without touching any caller."""

    async def send_otp_email(self, to_email: str, otp_code: str) -> None:
        print(f"[DEV] Sending OTP {otp_code} to {to_email}")