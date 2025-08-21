# RememberX — Single service (Railway ready)

- Frontend + Backend bashkë në një Dockerfile
- Google OAuth, Register/Login me email, verifikim email + OTP telefon (opsionale)
- Seed i 10 përdoruesve (aktivizo me `SEED_START=1`)

## Deploy në Railway
1) Lidhe repo-n në GitHub, Railway → Deploy from GitHub Repo.
2) Vendos ENV:
- SECRET_KEY=<i gjatë>
- FRONTEND_URL=https://<app>.up.railway.app
- OAUTH_REDIRECT_URI=https://<app>.up.railway.app/auth/google/callback
- (opsionale) GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
- (opsionale) SMTP_HOST, SMTP_PORT=587, SMTP_USER, SMTP_PASS
- (opsionale) TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM
- (opsionale) DATABASE_URL=postgresql+psycopg://...  (për Postgres)

3) SEED (opsionale): vendos `SEED_START=1` vetëm një herë për të krijuar:
- admin@example.com / Admin123!
- user01@rememberx.test … user10@rememberx.test me fjalëkalimet `Temp!UserNN-RememberX`

## Lokal (Docker)
docker compose up --build
Hape http://localhost:8000
