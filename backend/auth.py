from fastapi import APIRouter, Depends, HTTPException, Response, Request
from fastapi.responses import RedirectResponse, JSONResponse
from authlib.integrations.starlette_client import OAuth
from itsdangerous import TimestampSigner, BadSignature
from sqlmodel import Session, select
from .config import settings
from .database import get_session
from .models import User, OTP
from datetime import datetime, timedelta
import jwt
from passlib.context import CryptContext
from .schemas import RegisterIn, LoginIn, ChangePasswordIn, ChangeNameIn, AdminCreateUserIn
from .utils import make_email_token, verify_email_token, send_email
from .deps import get_current_user, require_admin

router = APIRouter(prefix="/auth", tags=["auth"])

oauth = OAuth()
oauth.register(
    name='google',
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

@router.get("/google/login")
async def google_login(request: Request):
    redirect_uri = settings.OAUTH_REDIRECT_URI
    return await oauth.google.authorize_redirect(request, redirect_uri)

@router.get("/google/callback")
async def google_callback(request: Request, session: Session = Depends(get_session)):
    try:
        token = await oauth.google.authorize_access_token(request)
        if not token:
            return JSONResponse({"ok": False, "error": "no_token"}, status_code=400)
    except Exception as e:
        return JSONResponse({"ok": False, "error": "oauth_authorize_failed", "detail": str(e)}, status_code=400)

    try:
        userinfo = token.get('userinfo')
        if userinfo is None:
            resp = await oauth.google.get('userinfo')
            userinfo = resp.json()
    except Exception as e:
        return JSONResponse({"ok": False, "error": "userinfo_fetch_failed", "detail": str(e)}, status_code=400)

    email = userinfo.get("email")
    name = userinfo.get("name") or (email.split("@")[0] if email else None)
    avatar = userinfo.get("picture")

    if not email:
        return JSONResponse({"ok": False, "error": "no_email_in_userinfo", "userinfo": userinfo}, status_code=400)

    try:
        user = session.exec(select(User).where(User.email == email)).first()
        if not user:
            user = User(email=email, name=name, avatar=avatar, plan="free", role="member", email_verified_at=datetime.utcnow())
            session.add(user)
            session.commit()
            session.refresh(user)

        access_token = create_access_token({"sub": str(user.id), "email": user.email, "plan": user.plan, "role": user.role})
        response = RedirectResponse(url=f"{settings.FRONTEND_URL}/app")
        response.set_cookie("access_token", access_token, httponly=True, samesite="lax")
        return response
    except Exception as e:
        return JSONResponse({"ok": False, "error": "db_or_cookie_set_failed", "detail": str(e)}, status_code=500)

@router.post("/register")
def register(payload: RegisterIn, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == payload.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email ekziston")
    ph = pwd_context.hash(payload.password)
    user = User(email=payload.email, name=payload.name, password_hash=ph, plan="free", role="member")
    session.add(user)
    session.commit()
    session.refresh(user)
    token = create_access_token({"sub": str(user.id), "email": user.email, "plan": user.plan, "role": user.role})
    resp = JSONResponse({"ok": True})
    resp.set_cookie("access_token", token, httponly=True, samesite="lax")
    return resp

@router.post("/login")
def login(payload: LoginIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == payload.email)).first()
    if not user or not user.password_hash or not pwd_context.verify(payload.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Email ose fjalëkalim i pasaktë")
    # Optional: enforce email verification
    if not user.email_verified_at:
        raise HTTPException(status_code=403, detail="Email i pa verifikuar. Dërgo link te /auth/send-email-verification.")
    token = create_access_token({"sub": str(user.id), "email": user.email, "plan": user.plan, "role": user.role})
    resp = JSONResponse({"ok": True})
    resp.set_cookie("access_token", token, httponly=True, samesite="lax")
    return resp

@router.post("/logout")
def logout():
    response = JSONResponse({"ok": True})
    response.delete_cookie("access_token")
    return response

@router.post("/me/change-password")
def me_change_password(payload: ChangePasswordIn, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    if not user.password_hash or not pwd_context.verify(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Fjalëkalimi aktual i pasaktë")
    user.password_hash = pwd_context.hash(payload.new_password)
    user.must_change_password = False
    session.add(user)
    session.commit()
    return {"ok": True}

@router.post("/me/change-name")
def me_change_name(payload: ChangeNameIn, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    user.name = payload.name
    session.add(user)
    session.commit()
    return {"ok": True, "name": user.name}

@router.post("/admin/users/create")
def admin_create_user(payload: AdminCreateUserIn, session: Session = Depends(get_session), admin: User = Depends(require_admin)):
    exists = session.exec(select(User).where(User.email == payload.email)).first()
    if exists:
        raise HTTPException(status_code=400, detail="Email ekziston")
    user = User(
        email=payload.email, name=payload.name,
        password_hash=pwd_context.hash(payload.password),
        role=payload.role, plan="free", must_change_password=True
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"ok": True, "id": user.id}

# Email verification
@router.post("/send-email-verification")
def send_email_ver(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    if user.email_verified_at:
        return {"ok": True, "message": "Email tashmë i verifikuar"}
    token = make_email_token(user.id, user.email)
    verify_url = f"{settings.FRONTEND_URL}/auth/verify-email?token={token}"
    html = f"""<p>Përshëndetje {user.name},</p>
<p>Kliko lidhjen për verifikim:</p>
<p><a href="{verify_url}">Verifiko emailin</a></p>"""
    sent = send_email("Verifikimi i email-it", html, user.email)
    return {"ok": True, "sent": sent, "dev_token": (token if not sent else None), "verify_url": (verify_url if not sent else None)}

@router.get("/verify-email")
def verify_email(token: str, session: Session = Depends(get_session)):
    try:
        data = verify_email_token(token)
        uid = int(data["uid"]); email = data["email"]
    except Exception:
        raise HTTPException(status_code=400, detail="Token i pavlefshëm ose i skaduar")
    user = session.get(User, uid)
    if not user or user.email != email:
        raise HTTPException(status_code=404, detail="Përdoruesi nuk u gjet")
    user.email_verified_at = datetime.utcnow()
    session.add(user); session.commit()
    return RedirectResponse(url=f"{settings.FRONTEND_URL}/app")

# Phone OTP via Twilio (optional)
from datetime import timedelta as _td
import hashlib, os, random

def _hash_code(code: str) -> str:
    import hashlib
    return hashlib.sha256(code.encode()).hexdigest()

@router.post("/send-phone-otp")
def send_phone_otp(phone: str, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    code = f"{random.randint(100000, 999999)}"
    h = _hash_code(code)
    exp = datetime.utcnow() + _td(minutes=10)
    otp = OTP(user_id=user.id, type="phone", code_hash=h, expires_at=exp)
    session.add(otp)
    user.phone = phone
    session.add(user)
    session.commit()

    sid = os.getenv("TWILIO_SID"); token = os.getenv("TWILIO_TOKEN"); sender = os.getenv("TWILIO_FROM")
    sent = False; detail = None
    if sid and token and sender:
        try:
            from twilio.rest import Client
            client = Client(sid, token)
            client.messages.create(to=phone, from_=sender, body=f"RememberX OTP: {code}")
            sent = True
        except Exception as e:
            detail = str(e)
    return {"ok": True, "sent": sent, "dev_code": (code if not sent else None), "detail": detail}

@router.post("/verify-phone-otp")
def verify_phone_otp(code: str, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    otp = session.exec(select(OTP).where(OTP.user_id == user.id).order_by(OTP.created_at.desc())).first()
    if not otp:
        raise HTTPException(status_code=400, detail="S'ka OTP aktiv")
    if otp.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="OTP i skaduar")
    otp.attempts += 1
    if _hash_code(code) != otp.code_hash:
        session.add(otp); session.commit()
        raise HTTPException(status_code=400, detail="Kodi i pasaktë")
    user.phone_verified_at = datetime.utcnow()
    session.add(user); session.commit()
    return {"ok": True}
