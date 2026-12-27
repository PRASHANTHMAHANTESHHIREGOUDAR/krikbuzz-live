# Krikbuzz Live — 20-minute AI walkthrough preparation

Use this as your speaking guide. Speak slowly, open the actual files, and demonstrate the live link. Do not claim a test passed unless you ran it and saw the passing output.

## 20-minute walkthrough plan

| Time | What to show | Main point |
|---|---|---|
| 0–2 min | `README.md`, dashboard | What the product does; synthetic demo match disclaimer |
| 2–5 min | `app.py`: collections, `ensure_demo_match`, `current_score` | MongoDB data model and server-side score calculation |
| 5–8 min | `generate_ball`, `score_predictions`, `cricket_rules.py` | Legal balls, extras, wickets, over rollover and scoring |
| 8–11 min | `broadcast`, `/ws`, `static/app.js` reconnect | Persist-first event stream, sequence replay and gap recovery |
| 11–14 min | auth, prediction route, chat route | Server-side roles, prediction locking, rate limit and moderation |
| 14–17 min | `add_ai_commentary`, `/ask`, `ai_text` | Async commentary and data-grounded Q&A |
| 17–19 min | README scale answer | Single-process limits and Redis-based scale-out design |
| 19–20 min | tests + honest limitations | What is tested, what is not, next engineering steps |

## Explain the architecture in 45 seconds

“The browser uses a mobile-first HTML, CSS and JavaScript client. Flask exposes JSON endpoints and a WebSocket endpoint. MongoDB stores users, match state, every delivery, predictions and chat. A background simulator generates the synthetic `demo` match. The server writes each ball to MongoDB and then broadcasts it. Gemini is optional and is used for asynchronous commentary, Ask the Match responses and an additional moderation check. Deterministic fallbacks keep the demo usable if the model is unavailable.”

## High-value walkthrough questions and answers

### 1. How does a reconnecting fan receive every missed ball?

“Every delivery has a monotonically increasing `seq` stored in MongoDB. The browser stores the last sequence it processed and reconnects to `/ws?matchId=demo&since=<seq>`. The server subscribes the socket to its live queue first, then queries persisted balls with `seq > since` in ascending order. It sends the replay before draining the live queue. If the same ball appears in both replay and the queue, the sequence check skips the duplicate. If a sequence gap is detected, the server queries MongoDB for the missing range. The browser also calls the REST replay endpoint if it sees a gap. If a client queue overflows, the server asks that client to reconnect and replay rather than silently dropping balls.”

**Important scope:** this replay/fan-out design is implemented for one running process. The queue is in process memory; it is not shared across multiple workers or machines.

### 2. How do you prevent AI from inventing match statistics?

“The backend computes the scorecard and aggregates from persisted ball records. Ask the Match sends the user's question together with those computed facts, not arbitrary web content. Unsupported question categories are refused before calling the model. Generated answers are checked so they do not introduce numbers outside the verified facts and must retain the key answer values. If Gemini is missing, fails, or produces an answer that fails validation, deterministic backend wording is returned. This reduces hallucination risk; it does not mathematically guarantee that every natural-language sentence is correct.”

### 3. What breaks first at 100,000 concurrent fans?

“This prototype is a single-process application. The first constraints are likely WebSocket connection handling, per-client queues and memory, Python thread scheduling, MongoDB read/write pressure, and process-local rate limits. Running more workers alone is not enough because each worker would have a different in-memory subscriber set. I would move to stateless WebSocket/API nodes, Redis Pub/Sub or a durable stream for cross-node fan-out, shared rate limiting, indexed database queries, connection pooling, backpressure, CDN caching for static assets, and load testing. I have not implemented or benchmarked 100,000 concurrent fans in this build.”

### 4. How do you calculate overs correctly?

“An over is based on legal deliveries only. The backend stores `legal_balls` separately from total deliveries. A wide or no-ball adds runs but does not increment `legal_balls`. Overs are displayed as `legal_balls // 6` plus the remainder. The pure functions are in `cricket_rules.py` and have unit tests.”

### 5. How do predictions work?

“A fan submits one bucket for an innings and over. The server checks whether the requested over is the next unopened over. That check and the insert are protected by the same process lock used by ball generation, preventing a ball from starting between the check and insert. MongoDB also has a unique compound index on match, user, innings and over to prevent duplicate predictions. After the over's sixth legal ball, the server sums all runs in that over, including extras, determines the bucket, awards 10 points for exact and 3 for an adjacent bucket, then updates the leaderboard.”

### 6. Why does a wide not finish the over?

“A wide is an illegal delivery. It adds one extra run in this simulator, but does not increment the legal-ball counter. The next delivery is still the same ball number in the over. The over ends after six legal deliveries.”

### 7. How does the simulator work?

“A background thread generates one delivery at a minimum interval of three seconds. It chooses batting runs, wides, no-balls and wickets. A lock prevents the simulator and admin simulate endpoint from racing on the sequence and over counters. The demo uses synthetic player names and random outcomes; it is not connected to an official cricket feed.”

### 8. What happens if Gemini is unavailable?

“The live ball feed does not wait for Gemini. The ball is stored and broadcast first. Commentary runs asynchronously, and deterministic commentary is used if the model key is missing or the request fails. Ask the Match has deterministic answers for supported questions and refuses unsupported ones. Chat still has a local safety filter, while Gemini adds a moderation pass when configured.”

### 9. Is the chat rate limit global?

“No. It is five messages per ten seconds per user in this single process. If I scale to multiple instances, I would move the counter to Redis or another shared rate-limit store so users cannot bypass the limit by reconnecting to another node.”

### 10. Why is the first account an admin?

“The competition contract permits the first user or a seeded admin to be an admin. The signup handler gives the first registered account the admin role and all later signups the fan role. The simulate route checks the role on the server; it does not trust a role sent by the browser.”

### 11. Is the score data real?

“No. This is an always-live synthetic demo match built to demonstrate real-time delivery, replay, predictions and AI interactions. It is not an official live cricket data service.”

### 12. Is the win probability a real model?

“No. The momentum/probability-style percentage is explicitly labelled a demo estimate. It is a visual heuristic, not a trained or calibrated win-probability model.”

### 13. Does the project support multiple application instances?

“The current live fan-out uses in-memory queues and is designed for one application process. The README describes the next step: Redis Pub/Sub or a durable event stream to distribute balls between nodes. I would not claim multi-instance support is already implemented.”

### 14. What tests did you run?

“Separate pure unit tests cover overs, run rate, bucket boundaries and prediction points. The contract suite is an integration suite and needs MongoDB plus a running server. It includes a 50-client WebSocket test. I will report the exact output from the test run; I will not claim the 50-client test passed unless it actually did.”

### 15. What would you improve next?

“I would add Redis-based fan-out and rate limiting, a deployment health/metrics dashboard, stronger automated moderation evaluation, broader Ask-the-Match intent coverage, database migration/retention policies, and repeatable load tests against the actual hosting environment.”

## Commands to know

Run locally from the `Krikbuzz_Live` folder:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Add MongoDB URI, a private JWT_SECRET, and optionally your own GEMINI_API_KEY to .env
python app.py
```

In a second terminal, run the no-database unit tests:

```powershell
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -p "test_rules.py" -v
```

With MongoDB and the server running, run the live integration suite:

```powershell
python -m unittest discover -s tests -p "test_contract.py" -v
```

## Files to open during the walkthrough

- `app.py` — routes, authentication, simulator, WebSocket replay, AI calls.
- `cricket_rules.py` — pure overs, run-rate and prediction scoring rules.
- `static/app.js` — client reconnect, sequence handling, UI updates.
- `templates/index.html` and `static/style.css` — responsive interface.
- `tests/test_rules.py` — deterministic unit tests.
- `tests/test_contract.py` — live API and WebSocket integration checks.
- `README.md` — setup, API contract, architecture and limitations.

## Final rule

If the evaluator asks about something not implemented or not tested, say so clearly and explain the next design step. A precise limitation is better than claiming a feature that the code does not prove.


## Additional evaluator questions (16–35)

### 16. Why Flask?
“Flask keeps the HTTP API small and easy to inspect. Flask-Sock adds WebSocket routes without changing the Python stack.”

### 17. What is the role of MongoDB?
“It stores users, match state, immutable delivery history, predictions and chat so data survives a server restart.”

### 18. Why store every ball instead of only the current score?
“The delivery log is the source for replay, scorecard aggregation, predictions and Ask the Match. The current match document is a fast summary.”

### 19. What does `seq` mean?
“It is a monotonically increasing delivery identifier within the match. It lets clients detect gaps, ignore duplicates and request replay.”

### 20. Are wides and no-balls counted as balls in an over?
“No. They add runs but do not increment `legal_balls`. The over ends after six legal deliveries.”

### 21. Does the simulator represent all cricket laws?
“It models a limited subset needed for this demo: batting runs, wides, no-balls and wickets. It is not a full official scoring engine; for example, it does not model every dismissal or every extras subtype.”

### 22. How is the score calculated?
“The server increments total runs by `total_runs`, wickets by the wicket flag and legal balls only for legal deliveries. Run rate is total runs multiplied by six divided by legal balls.”

### 23. Can a fan call the simulator endpoint?
“No. The route requires a valid Bearer token and the server checks the database role is admin.”

### 24. Can a user become admin by sending `role: admin` in signup?
“No. Signup ignores any client-supplied role. The server assigns the first account admin on a fresh database; later accounts are fans.”

### 25. How are passwords stored?
“Werkzeug's password hashing helpers store a password hash. The plaintext password is not saved.”

### 26. What does a Bearer token contain?
“It contains a user subject, email, role claim and expiry, signed with the private JWT secret. Each protected request validates the token and reloads the user from MongoDB.”

### 27. What if the browser disconnects?
“It reconnects automatically with the last sequence saved in local storage. The server replays persisted balls after that sequence.”

### 28. What if a client is too slow?
“Each socket has a bounded queue. On overflow, the server drops that subscriber's queued backlog and sends a resync-required signal; the browser reconnects and retrieves the missing persisted deliveries.”

### 29. Does replay guarantee exactly-once delivery?
“The transport can deliver an event more than once around reconnect boundaries. The application uses sequence numbers and ignores already-processed sequence values, giving idempotent client processing for ball events.”

### 30. Why is the replay sent before queued live events?
“The socket subscribes before the history query. New live events queue during replay, so sending the persisted history first closes the gap between historical replay and live delivery.”

### 31. Why does AI commentary run in a background thread?
“The ball is persisted and broadcast immediately. A slow Gemini request must not hold up the live scoreboard. The deterministic fallback supplies a line if Gemini is missing or fails.”

### 32. What information does commentary receive?
“Only delivery fields such as over, ball, batter, bowler, runs, wicket, extras and total runs. It is instructed not to invent match history or player facts.”

### 33. What is the limitation of AI moderation?
“The local fallback is a small deterministic phrase/pattern filter, not a comprehensive safety classifier. Gemini adds a best-effort second check when configured. This should be described as basic demo moderation, not enterprise-grade moderation.”

### 34. Why can Ask the Match refuse a question?
“The endpoint only supports a defined set of statistics currently computed from the stored match. If a question asks for unavailable facts, it returns the stored-data refusal instead of guessing.”

### 35. What would Redis Pub/Sub change?
“Redis would let separate API/WebSocket processes publish and receive the same live events. The current in-memory queues work only inside one process. Redis would also be a suitable shared location for distributed chat rate limits, though durable replay would still come from the database or a stream.”


## Additional evaluator clarification: extras

The current demo simulator supports wides, no-balls, byes and leg-byes. A wide and a
no-ball add one automatic extra run; neither counts as a legal ball. A bye or leg-bye
adds the generated extras to the team total, is not credited to the batter, and counts
as a legal ball in this simplified scoring model. The application stores batter runs,
extras runs and total runs separately. Do not claim this is a complete Laws-of-Cricket
engine: advanced dismissals, penalty runs, free-hit rules and all edge cases are outside
this demo's implemented scope.

## Honest scalability answer

The current socket subscriber registry and chat rate-limit window are in process memory.
The supplied Procfile uses one Gunicorn worker. This prototype has not been load-tested
at 100,000 concurrent fans. To scale horizontally, use a shared pub/sub layer such as
Redis for cross-worker event fan-out, shared rate limiting, and a production WebSocket
gateway; then benchmark progressively with realistic clients.
