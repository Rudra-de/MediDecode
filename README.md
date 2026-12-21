# Clarity — AI Lab Report & Medical Jargon Explainer

Clarity helps users organize laboratory reports and understand medical terminology in plain English. It is educational software, not a diagnostic system. Always discuss results with a qualified healthcare professional.

> “This information is for educational purposes only and is not a medical diagnosis. Please consult a qualified healthcare professional for medical interpretation.”

## Objectives and features

- Account signup, login, logout, profile editing and account deletion.
- Private PDF report upload and original-file retention in MongoDB GridFS, report history and deletion.
- Manual result entry and status comparison against ranges supplied by the user or report.
- Optional OpenAI explanations and doctor questions, with medical safety instructions.
- Dashboard counts, result charts, printable browser view and downloadable text summaries.
- MongoDB user/report/result/explanation/session/audit collections and ownership filters.

## Technology and architecture

React 18, Vite, Tailwind CSS, Recharts and Axios provide the frontend. FastAPI, Pydantic, PyMongo Motor, PyMuPDF and the OpenAI Python SDK provide the backend. MongoDB stores account and report data. The browser calls the FastAPI `/api` routes; OpenAI credentials remain server-side.

```text
frontend/src/  React screens, API client and responsive styles
backend/app/   FastAPI routes, database, security and services
skills/        Project engineering and safety guide
```

MongoDB database defaults to `ai_lab_report_db`; collections are `users`, `lab_reports`, `test_results`, `ai_explanations`, `user_sessions`, `audit_logs`, and GridFS's `report_files.files`/`report_files.chunks`. User email, report history, session expiry, and hashed session token indexes are created on startup. User/report/result/session/explanation records are written by current routes; `audit_logs` is indexed but audit events are not yet emitted.

## Requirements and configuration

- Python 3.10 or newer, Node.js 20 or newer, and MongoDB.
- Copy `backend/.env.example` to `backend/.env` and configure a long random JWT key, MongoDB URL, frontend URL and optional OpenAI key/model. The backend loads `.env` from its working directory. Keep `.env` private; it is ignored by Git.
- Set `VITE_API_URL` in `frontend/.env` to the API prefix (for example `https://your-api.example/api`) for production.
- `OPENAI_API_KEY` and `OPENAI_MODEL` are server-side only. Default model is `gpt-4o-mini`.

## Run locally

Backend, from the `backend` directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend, from `frontend`:

```powershell
npm install
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). FastAPI docs are at `http://localhost:8000/docs`; health check is `/api/health`.

## API routes

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/signup`, `/api/auth/login` | Signup and bearer-token login |
| POST | `/api/auth/logout` | Revoke the current server session; client clears token |
| GET/PUT | `/api/profile` | Read or update current profile |
| PUT | `/api/profile/password` | Change password and revoke active sessions |
| DELETE | `/api/account` | Delete account and associated records (password required) |
| POST | `/api/reports/upload` | Validate PDF, extract text and save recognized results |
| POST | `/api/reports/manual` | Save a manually entered test result |
| POST | `/api/reports/{id}/reanalyze` | Re-run extraction on an owned, previously uploaded PDF |
| GET | `/api/reports` | List current user's reports |
| GET/DELETE | `/api/reports/{id}` | Read or delete an owned report |
| GET | `/api/reports/{id}/file` | Download an owned original PDF |
| GET | `/api/reports/{id}/summary` | Download a generated text summary |
| POST | `/api/explanations` | Generate guarded AI explanations |
| GET | `/api/health` | Database health check |

All routes other than signup, login and health require `Authorization: Bearer <token>`.

## Security and medical safety

Passwords are bcrypt hashed. Session token fingerprints are stored instead of raw bearer tokens. JWT authorization and user-scoped MongoDB filters guard private data. Uploads are limited by type, PDF signature and size. CORS is restricted to `FRONTEND_URL`. Login and signup use server-generated, five-digit image challenges that expire after five minutes and are single use. This basic CAPTCHA is not a substitute for a managed anti-bot service against sophisticated automated attacks. Errors do not expose stack traces. Never commit `.env` or publish medical records. Configure TLS, strong secrets, least-privilege MongoDB credentials, production monitoring and a managed CAPTCHA provider before public deployment.

Reference range extraction uses a conservative line pattern and can miss varied lab layouts. It does not invent missing ranges. Scanned PDFs fall back to Tesseract OCR when the binary is installed and available to the backend; otherwise upload returns a clear error. Logout revokes the current server session. The image CAPTCHA is a basic challenge and should be replaced or supplemented by a managed anti-bot service for a public deployment. These limitations need resolution for a production medical-data service.

## Verification

```powershell
# Frontend production compilation
cd frontend
npm install
npm run build

# Backend syntax compilation and unit checks
cd ..\backend
py -m compileall app
py -m pytest
```

No automated end-to-end suite is included yet. MongoDB, CAPTCHA, OpenAI, authorization isolation, and account deletion should be validated against dedicated non-production services before deployment.

## Deployment

- **Vercel:** deploy `frontend`, set `VITE_API_URL` to the Render API URL plus `/api`, and build with `npm run build`.
- **Render:** deploy the `backend` directory as a Python web service with start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set the environment variables from `.env.example` in Render's secret environment configuration.
- **MongoDB Atlas:** create a restricted database user and network policy, set `MONGODB_URL`, and use database name `ai_lab_report_db`.
- Set `FRONTEND_URL` to the exact Vercel origin and `BACKEND_URL` to the Render URL. Verify `/api/health` after deployment. Use HTTPS and rotate credentials if exposed.

## Screenshots

Add current dashboard and report-analysis screenshots here after running the application.

## Team contribution

Project contribution details can be added by the project team.
