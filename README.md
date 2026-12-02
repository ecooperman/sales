# Sales

Tracks what Evan is selling (for now, on Facebook Marketplace): each **item**, the **people who asked about it in the
order they first asked**, any price they offered instead of the asking price, and when each one is coming to pick it up.
It started life as a move-out clear-out (181 chats across 9 listings) and is meant to be reusable. Private: only administrators
(`ADMIN_EMAILS`) can use it, and it shows on the dashboard only for them.

## Run it

```bash
cd sales
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.main
```

Then open http://127.0.0.1:8100 (host/port are set in `app/config.py`).

The SQLite database (`sales.db`) is not created by the app itself -
`alembic upgrade head` creates it. This only needs to be run once for a
fresh install; see below for how schema changes are handled from here on.

## API-first design

The backend (`app/`) is a plain JSON REST API (`/docs` for the interactive
Swagger UI) with no knowledge of the frontend. The frontend (`static/`) is a
thin vanilla-JS client with no build step, talking to the API over `fetch`.
That separation means the backend can be tested and used entirely on its
own, and the frontend can later be swapped for something richer without
touching the API.

Endpoints (all under `/api`, all behind the sign-in gate):

| | |
|---|---|
| `GET/POST /items`, `PATCH/DELETE /items/{id}` | the things for sale (`status`: active, pending, sold, gone); the list carries each queue's counts and best offer |
| `GET/POST /items/{id}/inquiries` | the queue for one item, first to ask first (`position`), or add a person |
| `PATCH/DELETE /inquiries/{id}` | change a person: `status` (waiting, interested, scheduled, picked_up, passed, no_show), `offer`, `note`, `chat_url`, `pickup_at`/`pickup_place`. Giving a pickup time to someone Waiting or Interested schedules them; clearing it puts them back in line as Waiting |
| `GET /schedule` | everyone with a pickup time, soonest first |
| `POST /import` (`?dry_run=true` saves nothing and just reports what it would do) | load items and people (the shape the Marketplace Sync Chrome extension sends). Safe to repeat: an item is matched by title, a person by chat id (`thread_key`) or name + first-message time; a repeat only adds what Facebook knows (replied, offer, link) and never overwrites status, notes, pickup or an offer already on file. It also carries the buyer's Facebook rating (`buyer_rating` out of 5 and `buyer_rating_count`, always both or neither), which each new reading replaces |
| `GET /me`, `GET /version` | who is signed in; the deployed commit |
| `GET/POST/DELETE /tutorials/progress` | which tutorials this person has finished, passed on to the dashboard, which keeps them per person (`shared_python.tutorial_progress`); 503 locally unless `DASHBOARD_API_BASE` is set, and the menu then keeps them in the browser |

One-off load from a file (names buyers, so keep it in the ignored `seed/` folder):
`venv/bin/python -m app.load_json seed/marketplace-2026-11-28.json you@example.com`.

Pages: `/` (items, each opens to its queue), `/pickups.html` (scheduled pickups by day).

## Accounts

Same as every current app (see `time-management/app/access.py` and `shared-python`): the person signs in on the dashboard
(Auth0), which sets a session cookie on `.evancooperman.com`; `shared_python.accounts_gate` wraps the whole app, refuses
anyone without an account, and runs each request inside that person's scope (`shared_python.owned`) so every query is
filtered to them below the routes' own code. An administrator's account is made on first sign-in; anyone else has one only
if an administrator ticks Sales for them on the dashboard's Users page (that calls `GET/POST /api/users` and `PATCH
/api/users/{id}` here, administrators only) and can be turned off the same way. Everything a person creates carries `owner_id` (`owned.OwnedMixin`).

Locally every request is `DEV_USER_EMAIL` (default `dev@localhost.test`). Tests (`pytest`) run the real migrations on a throwaway
database; `tests/test_access.py` signs in people and checks each is refused the other's rows on every route (two administrators, and a
friend an administrator let in), that a friend who was never added or was removed gets nothing, and that only administrators can use the Users routes.

## Schema changes (Alembic)

Schema is owned by migrations under `migrations/versions/`, not by wiping
`sales.db`. To change the schema:

```bash
# 1. Edit app/models.py as usual
# 2. Generate a migration from the diff
alembic revision --autogenerate -m "short description"
# 3. Look over the generated file in migrations/versions/ - autogenerate
#    is good but not infallible (e.g. it won't detect a plain column rename
#    on its own)
# 4. Apply it
alembic upgrade head
```

This preserves existing data. Useful commands: `alembic current` (what
revision the db is at), `alembic check` (does the db match `models.py`
right now), `alembic downgrade -1` (undo the last migration).

SQLite can't `ALTER TABLE` to add a constraint directly, so
`migrations/env.py` has `render_as_batch=True` set, which makes autogenerate
wrap those changes in `op.batch_alter_table(...)` (SQLite rebuilds the table
under the hood). If autogenerate produces a `batch_op.create_foreign_key(None,
...)` / `drop_constraint(None, ...)` call, give it an explicit name in both
`upgrade()` and `downgrade()` - SQLite's batch mode needs a name to
reference, and will fail with `ValueError: Constraint must have a name`
otherwise.

## Upgrading to Postgres later

Everything goes through SQLAlchemy + Alembic, so moving off SQLite is mostly
a matter of swapping `DATABASE_URL` in `app/database.py` (and
`sqlalchemy.url` in `alembic.ini`) for a Postgres connection string,
installing a driver (`psycopg`), and running `alembic upgrade head` against
the new database - no application code depends on SQLite specifics.

## Tutorials

Every page has a **Tutorials** entry in the menu and loads the shared tutorial layer (`tutorial.js` in shared-assets, see its README); this app is its first use.
`static/tutorials.js` holds the four tutorials as plain data: "Find your way around" (points only, including the How this app works card), "Add an item and see who
asked" (fills the Add item form but stops before saving, and says what the button would do), "Keep track of someone who asked" (opens an item, then the first person's
Edit form field by field: offer, replied, pickup time and place, note; stops before Save) and "From a pickup time to the Pickups page" (the first to cross pages: starts on
Items at a person's pickup time, has you press Pickups in the menu, and carries on there with the day groups, a pickup row and its Picked up / No-show / Back in line
buttons, which it only points at). The two that need people under an item stop with one clear reason when the item has none. None creates, changes or sends anything:
the shared runner stops form submits and clicks outside the highlighted thing while a tutorial runs. Each script says the page it starts on (`page: "/"`), and a step with
`page:` moves it (written before its `target`). Steps point at `data-tour="..."` attributes; `tests/test_tutorials.py` fails if a step's target is not on the page that step
is on (Items: `templates/index.html`, `static/app.js`, `static/nav.js`; Pickups: `templates/pickups.html`, `static/pickups.js`, `static/nav.js`), so keep the attributes when restyling.

## Deploying

Runs as a systemd service on the Digital Ocean droplet at sell.evancooperman.com, reached through a
Cloudflare Tunnel (no inbound ports opened on the droplet); people sign in on the dashboard, see
`DEPLOYMENT.md` ("Sales") and `deploy/sales.service`.

One-time setup on the droplet (the `shared-python` package must already be cloned
at `/opt/apps/shared-python`, owned by `deploy`, because `requirements.txt` installs
it from `../shared-python` - see `DEPLOYMENT.md`):

```bash
sudo mkdir -p /opt/apps/sales && sudo chown deploy:deploy /opt/apps/sales
# as the deploy user:
git clone <this repo's SSH URL> /opt/apps/sales
cd /opt/apps/sales
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
sudo cp deploy/sales.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sales
```

Then add an ingress entry for `127.0.0.1:8100` to `/etc/cloudflared/config.yml` and route DNS for its
hostname (`cloudflared tunnel route dns <tunnel-name> sell.evancooperman.com`); the full list of steps is in `DEPLOYMENT.md`.

Ongoing deploys are automatic: `.github/workflows/deploy.yml` runs on every
push to `main` - it SSHes in, pulls, reinstalls dependencies, runs `alembic
upgrade head`, and restarts the service. Needs these repo secrets set once
(Settings -> Secrets and variables -> Actions): `DO_HOST`, `DO_USER` (the
`deploy` user), `DO_SSH_KEY` (that user's private key).

## Notes

- The Chrome extension that reads the Selling inbox is `chrome-extensions/marketplace-sync-chrome-extension` (a Sync button posting to `POST /api/import`).
- The top of the Items page has a collapsible "How this app works" card (what the app is for, the extension, first-to-ask order, manual updates, Send feedback). It is open the first time and remembered as closed in that browser's localStorage; its links go to `/extension.html` and `/?feedback=1` (the shared shortcut that opens the feedback form).
- `/extension.html` (the Extension entry in the menu) is the install and how-to-use page for that extension, with its download: `GET /api/extension` says which zip is newest and `GET /extension/download` serves it (`app/extension.py`). The zips live in `extension/`; the extension's `release.py` writes the newest one there (see its README, "Releasing a new version"). The page's "Let the server accept it" step (the extension's id in `CSRF_TRUSTED_ORIGINS` on the droplet) is the one thing it cannot do for you.
- Facebook's times are local with no zone, and are stored as given (naive local time).
- The queue order is each buyer's `first_asked_at`, set by the extension from the time of their first message. Facebook prints those times as wording ("Friday 3:02pm", "Yesterday"), so the extension works out the day from the day of the sync, to the minute; a later sync moves it only earlier (a chat first read before its start had loaded gave a late time), never later. See "How the order is worked out" in the extension's README; edit the "asked" field on a person to correct one.
