# CounselBot Next.js Frontend

This component provides the login and chat interface for the CounselBot FastAPI backend.

## Requirements

- Node.js 20 or later
- The FastAPI backend running on port 8000
- A configured Groq API key in the project-root `.env`

## Setup

```powershell
cd problem_6
npm install
Copy-Item .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

If the backend runs on another host, set `NEXT_PUBLIC_API_URL` in `.env.local`.

## Demo accounts

Sign in by typing the username and password. Each demo user's password is in `veridian_legal_dataset/users_seed.json`.

| Username | Role | Matter assignments |
|---|---|---|
| gc.sharma | general_counsel | All matters (*) |
| adv.rao | corporate_counsel | MTR-017 |
| adv.nair | corporate_counsel | MTR-031 |
| adv.khan | litigation_counsel | MTR-031, MTR-044 |
| adv.iyer | litigation_counsel | MTR-044 |
| comp.deshpande | compliance_officer | MTR-023 |
| comp.bose | compliance_officer | None |
| para.sneha | paralegal | MTR-017 |

## Implemented behavior

- Login requires typing username and password; the 8 demo accounts are listed on the login screen for reference.
- JWT stored only in browser local storage and sent as `Authorization: Bearer`.
- `/chat` sends only `{ "question": ... }`; role and matter identity are never sent by the frontend.
- `/me` supplies the active role, accessible collections and matter assignments.
- Chat responses show Hybrid RAG or SQL RAG.
- Document responses show source document, section title and collection.
- Role restrictions use the backend's specific refusal response.
- Matter-wall and unavailable-document responses use the backend's neutral result status.
- Logout removes the local token and profile.
