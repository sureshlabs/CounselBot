# Component 6 Code Walkthrough

| File | Purpose |
|---|---|
| `app/page.tsx` | Redirects `/` to `/login` |
| `app/login/page.tsx` | Login screen: username/password form plus the list of 8 demo accounts |
| `app/chat/page.tsx` | Chat screen: sidebar badges, messages, question box |
| `lib/api.ts` | `login`, `getMe`, `sendChat` calls to the FastAPI backend |
| `lib/auth.ts` | Keeps the JWT and `/me` profile in `localStorage` |
| `app/globals.css` | Styles |

## Flow

1. **Login:** the user types a username and password; submitting the form calls `POST /login`, then `GET /me` with the returned token. The token and profile are saved and the user goes to `/chat`. A wrong password shows the backend's "Invalid credentials".
2. **Sidebar:** shows the role, accessible collections and matter assignments from `/me` as badges (`*` shows as "All matters", an empty list as "No matter assignments").
3. **Asking:** `sendChat` posts only `{ "question": ... }` with `Authorization: Bearer <token>`. Role and matters are never sent; the server reads them from the token. A 401 (expired or invalid token) signs the user out.
4. **Each response shows:**
   - `retrieval_type` as a `Hybrid RAG` or `SQL RAG` label
   - `access_status = role_restricted`: a "Role restricted" badge with the backend's message, which names the role and the allowed collections
   - `access_status = no_accessible_results`: the backend's neutral message, unchanged. A matter wall and "no such document" look identical, so nothing reveals that a restricted matter exists
   - `sources`: document name, section title and collection for every document-based answer (empty for SQL and blocked answers)
5. **Sign out** clears the token and profile and returns to `/login`.
