# CMSC 128 Lab 4: Refactored Multi-Account To-Do Lists (UBAC)

This project combines the Activity 1 to-do CRUD application with Activity 2 registration, login, password hashing, and persistent sessions. Each authenticated account has a private personal list and can participate in collaborative lists.

## Features

- Register and log in using a username or email; passwords are stored as Werkzeug password hashes.
- Persistent SQLite accounts, personal tasks, collaborative lists, memberships, and password-reset tokens.
- Personal tasks are visible and editable only by their owner.
- Create collaborative lists, add registered users by username or email, and see lists you own or have joined.
- Members can create, view, edit, complete, and delete tasks in lists they belong to.
- Flask-Login protects profile, list, membership, and task endpoints. The server checks list membership and task ownership for every operation.
- Profile editing and logout are included. Password-reset token display is available only in the explicitly enabled local demo mode.

## Activity 1–3 Integration and Activity 4 Refactor

The Activity 2 authentication work was branched from the Activity 1 CRUD app. Activity 3 added UBAC on top of that history, and Activity 4 is developed on `act4-refactor` from the merged Activity 3 work. This keeps the original CRUD and authentication history while refining the existing app rather than replacing its stack.

The Activity 4 refactor keeps the Flask/SQLite/vanilla-JavaScript stack and preserves the ownership checks. Environment configuration is loaded when the app is created, and the collaborative-list endpoint eager-loads its owner and memberships instead of issuing relationship lookups for each list. The schema already references users by IDs and indexes task ownership/list IDs and list membership lookup columns. Form submissions now disable their submit button, announce a busy state to assistive technology, and show a "Working..." label until the request finishes; existing live regions report success and errors, and the stylesheet includes a mobile breakpoint.

## Data Model

- `users`: account identity and password hash.
- `tasks`: task details, `user_id` for the creating/owning account, and nullable `list_id`. Personal tasks have no `list_id`; collaborative tasks point to a collaborative list.
- `collaborative_lists`: list name and `owner_id`. The owner may add other registered users.
- `collaborative_list_memberships`: unique `(list_id, user_id)` membership rows. The owner is authorized through `owner_id` and does not need a duplicate membership row.
- `password_reset_tokens`: one-time reset token, owning user, creation/expiry timestamps, and used status. Account passwords themselves are hashed.

The SQLite database file is `DATABASE` in the project root. Existing Activity 2 records are preserved; startup adds the collaborative-list tables and the task `list_id` column when needed. New personal and collaborative tasks are assigned to the authenticated user, and the database does not duplicate user profile data in task records.

## Authorization and Example API Operations

The UI selection is not trusted as authorization. Protected endpoints check the session user on the server:

| Operation | Endpoint | Server-side access rule |
| --- | --- | --- |
| Register / login | `POST /api/register`, `POST /api/login` | Creates a password hash or authenticates credentials |
| Read visible collaborative lists | `GET /api/lists` | Returns only lists owned by the user or where they have a membership |
| Create a collaborative list | `POST /api/lists` | Sets `owner_id` from the logged-in session |
| Add a member | `POST /api/lists/<list_id>/members` | Requires the logged-in user to own the list |
| Read personal tasks | `GET /api/tasks` | Filters by the current user's `user_id` |
| Read shared tasks | `GET /api/tasks?list_id=<id>` | Requires owner or membership access to that list |
| Create a task | `POST /api/tasks` | Uses the session user as `user_id`; shared-list creation also checks membership |
| Update / delete a task | `PUT/DELETE /api/tasks/<task_id>` | Requires personal ownership or access to the task's collaborative list |
| Read / update profile | `GET/PUT /api/profile` | Requires authentication and accesses only `current_user` |

An inaccessible or unknown list/task returns a 404-style response, preventing ID changes from revealing another user's private data. An unauthenticated request returns 401.

## Local Installation and Run

1. Install Python 3 and open a terminal in the repository root.
2. (Recommended) Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`), then set a unique `SECRET_KEY` to the generated value. Generate one with:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Put the generated value in `.env` as `SECRET_KEY=<generated-value>`. `.env` is ignored by Git. Shell environment variables override values from `.env`. `DATABASE_PATH` defaults to the project-root `DATABASE` SQLite file; keep that file in a persistent location for data to survive restarts.
5. Start the development server (debug mode is off unless `FLASK_DEBUG=1` is explicitly set):

   ```bash
   python app.py
   ```

6. Open <http://127.0.0.1:5000/>. Register two separate demo accounts through the registration page, create 3-5 personal tasks for each, and use one account to create a collaborative list and add the other by username/email.

Password recovery email delivery is not implemented. The reset-token response is disabled by default; to demonstrate the existing local-only reset flow, set `ENABLE_DEMO_RESET_TOKEN=1` in `.env`. Never enable this token-return mode on a public deployment.

## Deployment and Demo Access

This repository currently documents the minimum web deployment tier: serve the app locally and expose it using a dedicated HTTPS tunnel. A tunnel URL only works while both the app and tunnel process are running, and is not permanent hosting.

1. Install Cloudflare's quick-tunnel client (`winget install --id Cloudflare.cloudflared --exact`) and open a new terminal.
2. Start the app from the repository root with a strong `SECRET_KEY`, `COOKIE_SECURE=1`, and `ENABLE_DEMO_RESET_TOKEN=0` in `.env`. The app refuses to start in secure-cookie mode without a configured secret, restricts session cookies to HTTPS, disables debug mode, and prevents returning password-reset tokens in the public response.
3. In a second terminal, start the HTTPS tunnel: `cloudflared tunnel --url http://127.0.0.1:5000`.
4. Give the instructor the HTTPS URL printed by `cloudflared` and verify it from a phone on mobile data or another device/network before the defense.
5. Keep both terminals running during the demo. When the app or tunnel stops, the temporary URL will no longer work.

**Current temporary demo URL (checked November 30, 2026):** <https://gnu-cultural-soundtrack-emerging.trycloudflare.com/>. This quick-tunnel URL is not permanent and may stop working or change when the tunnel process exits; check it again before the defense.

No permanent hosted URL is claimed here. Never commit tunnel tokens or hosting credentials. Set `COOKIE_SECURE=0` for local HTTP development; use `COOKIE_SECURE=1` when accessing the app through an HTTPS tunnel.

## Manual Activity 3 Verification

1. Register User A and User B through the application.
2. Create personal tasks under both accounts and verify each account sees only its own.
3. As User A, create a collaborative list and add User B by username or email.
4. Confirm the list and its tasks appear for both users, while a separate list owned by User B does not appear for User A unless User A is added.
5. Create, edit, complete, and delete a shared task as each member.
6. While logged in as User B, try changing a User A-only task ID in a request. The server must return 404 and leave the task unchanged.
7. Refresh the page and restart the backend. Confirm the session and each user's personal/shared lists and tasks persist.

## Tech Stack

| Layer | Choice |
| --- | --- |
| Backend | Python + Flask |
| Authentication | Flask-Login |
| ORM / database | Flask-SQLAlchemy + SQLite |
| Password hashing | Werkzeug |
| Frontend | HTML, CSS, and vanilla JavaScript |

## Activity 4 Validation Checklist

- Run `python -m pytest -q` after installing the requirements.
- Register two accounts and check that each sees only its own personal tasks.
- Create a collaborative list, add the second account, and verify both members can use its tasks while a non-member cannot access it.
- Refresh the page and restart the app to confirm sessions and SQLite data persist.
- Test the tunnel URL from another device/network before the defense; a localhost-only check does not verify deployment.
