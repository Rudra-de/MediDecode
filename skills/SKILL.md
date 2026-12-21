# Project engineering guide

## Role and context
Clarity is an educational lab report explainer, not a medical device or diagnostic system. The frontend is React/Vite and the API is FastAPI with MongoDB and optional OpenAI explanations.

## Architecture and coding standards
- Keep route handlers focused on HTTP validation and response shaping; put reusable business logic in `backend/app/services`.
- Use async MongoDB calls, UTC timestamps, Pydantic validation and stable `/api` routes.
- The browser communicates through `frontend/src/api.js`; never put provider credentials in frontend code.
- Keep user ownership in every private database query. Store report text only with the owning report.
- Use clear, accessible labels, responsive layouts and real loading/error states.

## API design rules
- Return appropriate 4xx/5xx HTTP status codes and safe, actionable messages.
- Validate uploaded PDFs, size, input lengths and object identifiers.
- All report, profile and explanation endpoints require bearer authentication.
- Never trust a report ID without matching the authenticated user ID.

## AI prompting and guardrails
- AI output is educational and must not diagnose, prescribe, or suggest treatment.
- Pass only the supplied laboratory data; never invent values or reference ranges.
- Require structured JSON and validate its shape before display or persistence.
- Include the exact educational disclaimer in every analysis experience.

## Security and verification
- Read secrets only from environment variables; keep `.env` ignored.
- Set a long random JWT signing key, restrict CORS to the deployed frontend, and use HTTPS in production.
- Use a real CAPTCHA provider integration before public deployment; a server-side shared token is only a local integration placeholder.
- Use MongoDB credentials with least privilege, configure backups and retention, and avoid logging medical text or credentials.
- Run `npm run build` in `frontend`; use `python -m compileall app` and the documented API workflow for backend verification.
- Document limitations honestly. OCR requires Tesseract and is not automatically enabled in this baseline.
