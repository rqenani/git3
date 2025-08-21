import smtplib, os, ssl
from email.mime.text import MIMEText
from email.utils import formataddr
from itsdangerous import URLSafeTimedSerializer
from .config import settings

def get_serializer():
    return URLSafeTimedSerializer(settings.SECRET_KEY, salt="verify-salt")

def make_email_token(user_id: int, email: str) -> str:
    s = get_serializer()
    return s.dumps({"uid": user_id, "email": email})

def verify_email_token(token: str, max_age: int = 60*60*24*2):
    s = get_serializer()
    return s.loads(token, max_age=max_age)

def send_email(subject: str, html: str, to_email: str) -> bool:
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    pwd = os.getenv("SMTP_PASS")
    from_email = os.getenv("SMTP_FROM", user or "no-reply@example.com")

    if not host or not user or not pwd:
        return False

    msg = MIMEText(html, "html", "utf-8")
    msg["Subject"] = subject
    msg["From"] = formataddr(("RememberX", from_email))
    msg["To"] = to_email

    ctx = ssl.create_default_context()
    with smtplib.SMTP(host, port) as server:
        server.starttls(context=ctx)
        server.login(user, pwd)
        server.sendmail(from_email, [to_email], msg.as_string())
    return True
