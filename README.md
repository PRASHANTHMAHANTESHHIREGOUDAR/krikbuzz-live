# Krikbuzz Live — Competition Build

A mobile-first cricket match centre built with **Python / Flask, MongoDB, Flask-Sock WebSockets, vanilla JavaScript and optional Gemini AI**. The always-live match is a synthetic simulator (`id: demo`), not an official live-score feed.

## 1. Fast Windows setup

**Prerequisites:** Python 3.10+, MongoDB running locally or a MongoDB Atlas URI, and internet access only if you want Gemini AI.

1. Extract this ZIP and open the `Krikbuzz_Live` folder in VS Code.
2. Copy `.env.example` to `.env`.
3. In `.env`, set `MONGO_URI`, a long random `JWT_SECRET`, and optionally your own `GEMINI_API_KEY`.
4. Double-click `run_windows.bat` (it creates the virtual environment and installs packages on first run), or run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env, then:
python app.py
```

Open `http://127.0.0.1:5000`. MongoDB must be reachable. `GET /api/health` returns exactly `{"status":"ok"}` when MongoDB is reachable.

### Admin access

On a fresh database, the first account registered through signup receives `admin`; later accounts receive `fan`. For an existing database, create/promote an admin from the terminal:

```powershell
python app.py --create-admin
```

Public signup never accepts a role field. `POST /api/matches/<id>/simulate` is protected by server-side admin authorization.

## 2. Environment

| Variable | Purpose |
|---|---|
| `MONGO_URI` | Local MongoDB or Atlas connection string |
| `MONGO_DB` | Database name (default `krikbuzz`) |
| `JWT_SECRET` | Signing secret; replace before deployment |
| `JWT_HOURS` | Token lifetime |
| `GEMINI_API_KEY` | Optional private Gemini key; blank means safe fallbacks |
| `GEMINI_MODEL` | Gemini model name (default `gemini-2.5-flash`) |
| `SIMULATOR_ENABLED` | Enable/disable background demo simulator |
| `BALL_INTERVAL_SECONDS` | Simulator interval; minimum 3 seconds |
| `PORT` | HTTP port (default 5000) |

Never paste an API key into source code, screenshots, chat, or Git. Keep `.env` private.

## 3. API contract

- `GET /api/health` → `{ "status": "ok" }`
- `POST /api/auth/signup` → `{token,user:{id,email,name,role}}`
- `POST /api/auth/login` → `{token,user:{id,email,name,role}}`
- `GET /api/matches` → array containing `id: "demo"`
- `GET /api/matches/<id>/balls?since=N` → `{ "balls": [...] }`, ascending `seq`, strictly greater than `N`
- `WS /ws?matchId=demo&since=N` → ball messages with `type`, `seq`, `ball`; commentary and other events use their own `type`
- `POST /api/matches/<id>/predictions` → bearer token; one prediction per user / innings / over
- `GET /api/matches/<id>/leaderboard` → sorted points and prediction accuracy
- `POST /api/matches/<id>/chat` → bearer token; process-local limit of five messages per ten seconds; moderation rejects known harmful terms with 422 and optional Gemini moderation can add a second opinion
- `POST /api/matches/<id>/ask` → answer grounded in backend-computed score, batter, bowler and phase aggregates; safe fallback declines unsupported questions
- `POST /api/matches/<id>/simulate` → admin bearer token only

## 4. Architecture

```mermaid
flowchart TD
  Browser[Mobile / Desktop Browser] <-->|HTTP JSON| Flask[Flask API]
  Browser <-->|WebSocket /ws| Hub[Flask-Sock fan-out]
  Flask <--> Mongo[(MongoDB: users, matches, balls, predictions, chat)]
  Simulator[Background ball simulator] --> Mongo
  Simulator --> Hub
  Hub --> Browser
  AI[Gemini API - optional] -. async commentary / moderation / Ask .-> Flask
  PWA[Service Worker + localStorage] --> Browser
```

A ball is persisted and broadcast before the asynchronous Gemini commentary request starts. Each WebSocket subscriber has a bounded queue; if a slow client falls behind, it receives a resync instruction and reconnects using its last processed sequence so the persisted event log can replay the gap instead of silently dropping balls. Prediction-window validation is serialized with ball generation to prevent a prediction slipping in after an over starts. When Gemini is unavailable, deterministic commentary and grounded Ask fallbacks remain available. The simulator tracks legal deliveries separately from wides/no-balls and rolls through demo innings; generated players and outcomes are synthetic.

## 5. Offline and fan features

- PWA manifest, SVG app icon and service worker cache the app shell/static assets.
- The browser stores the latest scorecard and recent ball list in `localStorage` for an offline cached view. Offline mode cannot generate new live balls or submit actions.
- Wicket alerts use the browser Notifications API and a short Web Audio chime after permission is granted. Notifications require localhost or HTTPS and user permission.
- Voice Ask uses native `SpeechRecognition` / `webkitSpeechRecognition`; browser support varies (Chrome is recommended). Text input remains available.
- Live momentum sparkline updates from the run rate. The displayed win-probability-style percentage is a **demo heuristic**, not a trained or statistically calibrated win-probability model.

## 6. Automated tests

Run the pure scoring-rule unit tests (no MongoDB or running server required):

```powershell
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -p "test_rules.py" -v
```

Run the live contract/integration suite only after MongoDB and the Flask server are running:

```powershell
python -m unittest discover -s tests -p "test_contract.py" -v
```

The integration suite checks health, auth shape/Bearer enforcement, demo match and replay ordering, fan admin denial, chat moderation/rate limiting, Ask fallback, prediction scoring, and 50 simultaneous WebSocket clients receiving the next ball. The 50-client timing assertion measures arrival spread after the next simulator delivery; run it on a stable machine/network. It is an integration check, not a guarantee for every hosting provider. **Do not say this suite passed unless you ran it and saw all tests pass.**

To test a deployed instance, set `$env:KRIKBUZZ_URL='https://your-host'` before running the integration suite.\n
## 7. Walkthrough cheat sheet

**1. How does reconnect replay avoid missed balls?**

The browser stores its last processed `seq` and reconnects with `since=<seq>`. The server attaches a per-connection queue before reading persisted history, replays stored events in ascending sequence order, then drains queued live events. Duplicate sequence numbers are ignored and a detected sequence gap triggers a database catch-up query. This closes the replay/live handoff race for a single running process.

**2. How are AI hallucinations reduced?**

The backend computes score, run rate, top scorers and strike rates, wicket-takers, and phase runs from persisted deliveries. Only those verified aggregates are sent to Gemini with an explicit no-invention/refusal instruction. If Gemini is unavailable, deterministic answer handlers answer a small set of supported questions and refuse unknown questions. Model output is still probabilistic; do not claim mathematical hallucination prevention.

**3. What breaks first at 100,000 concurrent fans?**

The single Flask process's socket connections, per-process memory/queues, CPU scheduling and MongoDB write/read pressure become bottlenecks. Multiple app instances also cannot share in-memory subscriber queues or process-local rate limits. A scalable design uses stateless web nodes, Redis Pub/Sub (or a durable event stream) for cross-node fan-out, shared/distributed rate limiting, indexed MongoDB reads, connection pooling, backpressure, CDN delivery for static assets, and load-tested capacity planning. This ZIP does **not** implement Redis clustering or prove 100k-client capacity.

## 8. Important scope and honesty

- The demo match is synthetic, not official cricket data.
- The probability meter is a visual heuristic, not a predictive ML model.
- Chat throttling and WebSocket fan-out are single-process. Use one app worker for this prototype; multi-worker/multi-instance deployment needs shared pub/sub and distributed coordination.
- The automated test suite is included, but must be run on your machine with MongoDB and the server running. Do not state that the 50-client test passed unless its output confirms it.
- Browser push and speech recognition depend on browser permissions/support. Offline mode is a cached read-only view.


## 9. MongoDB setup

**Local Windows:** install MongoDB Community Server, start the MongoDB service, and keep `MONGO_URI=mongodb://127.0.0.1:27017/krikbuzz`.

**MongoDB Atlas:** create a free/appropriate cluster, create a database user, add your deployment IP to Network Access (for a hosted service, use its documented outbound IP strategy), copy the `mongodb+srv://...` connection string, and put it in `MONGO_URI`. URL-encode special characters in the database password. Do not commit the connection string.

Collections used: `users`, `matches`, `balls`, `predictions`, `chats`. Startup attempts to create unique/indexed fields for email, match sequence, prediction uniqueness and chat lookup. Back up production data before changing indexes or schemas.

## 10. Deployment

A `Procfile` is included for platforms that support it. The recommended single-instance command is:

```bash
gunicorn --worker-class gthread --workers 1 --threads 100 --bind 0.0.0.0:$PORT app:app
```

Set these environment variables in the host dashboard: `MONGO_URI`, `MONGO_DB`, `JWT_SECRET` (32+ random characters), `FLASK_ENV=production`, `GEMINI_API_KEY` (optional), `GEMINI_MODEL`, `SIMULATOR_ENABLED=true`, `BALL_INTERVAL_SECONDS=3`, and the platform's `PORT`. Do not upload `.env`. Use one worker for this in-memory WebSocket fan-out prototype; multiple workers will have separate subscriber queues and simulator threads. Confirm the host supports WebSocket upgrades and long-lived connections, and configure its proxy idle timeout accordingly. The single-process design is not a multi-instance scale-out architecture.

For a private Gemini key, create one in Google AI Studio and set `GEMINI_API_KEY` in your local `.env` or hosting provider's secret/environment settings. The app sends the key in the `x-goog-api-key` request header. No key is needed to run the fallback experience.

## 11. Windows PowerShell exact commands

```powershell
cd .\Krikbuzz_Live
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
python app.py
```

Open another PowerShell window in the same folder:

```powershell
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -p "test_rules.py" -v
# Only with MongoDB and the server already running:
python -m unittest discover -s tests -p "test_contract.py" -v
# Optional test against a deployment you control:
python tests/load_websockets.py --url https://YOUR-HOST --clients 50
```

## 12. API response details

All error responses use `{"error":"..."}`. Signup returns HTTP 201 with a `token` and public `user` object; login returns the same shape with HTTP 200. Protected routes require `Authorization: Bearer <token>`. Ball replay returns `{"balls":[...]}` in ascending sequence order. WebSocket ball events are JSON objects with `type:"ball"`, `seq`, and `ball`. Prediction submission returns HTTP 201 on success and HTTP 409 for a locked/duplicate prediction. Chat success returns HTTP 201; rate limit is HTTP 429; blocked message is HTTP 422.

## 13. Verified checks for this packaged source

The packaging environment did not have Flask, Flask-Sock, Flask-CORS or PyMongo installed and had no package-index network access. MongoDB was not available. Therefore the live Flask/MongoDB/WebSocket integration suite and real Gemini calls could not be executed here. Pure cricket-rule unit tests, Python bytecode compilation and browser JavaScript syntax checks were executed; see `AUDIT_RESULTS.md` for exact results. The 50-client script is supplied for a controlled host, not represented as a completed benchmark.


## Delivery extras supported by the demo simulator

The simulator can generate ordinary deliveries, wides, no-balls, byes and leg-byes.
Wides and no-balls add the one-run penalty and do not advance the legal-ball count.
Byes and leg-byes are credited to extras (not to the batter) and count as legal
balls in this simplified simulator. The `extras_runs`, `runs`, `total_runs`, and
`legal` fields on each stored ball make that split explicit. This is a demo scoring
model, not a complete implementation of every Laws of Cricket dismissal or penalty.

## Local verification performed for this package

The pure cricket-rule suite contains 15 tests and can run without MongoDB or Flask:

```powershell
python -m unittest discover -s tests -p "test_rules.py" -v
python -m py_compile app.py cricket_rules.py tests/test_rules.py tests/test_contract.py tests/load_websockets.py
node --check static/app.js
```

The live contract suite (`tests/test_contract.py`) requires the full dependencies,
a running MongoDB instance, a running app, and a configured environment. It was not
executed as part of this package build. The optional WebSocket script is a smoke test,
not a sustained capacity benchmark.
