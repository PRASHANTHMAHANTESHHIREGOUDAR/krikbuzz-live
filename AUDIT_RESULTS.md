# Krikbuzz Live — Round 2 final package audit

## Source package
The existing Flask + MongoDB + Flask-Sock project was retained. The package contains the
application, frontend, PWA assets, documentation, environment template, deployment
Procfile, contract tests, pure rule tests, and optional WebSocket smoke-test script.

## Changes made in this pass
- Added a normalized scoring helper for ordinary balls, wides, no-balls, byes and leg-byes.
- Expanded the simulator to generate byes and leg-byes. Batter runs, extras runs, total
  runs, legal-ball status and ball-faced status are represented separately.
- Added four rule tests for extras arithmetic and invalid delivery combinations.
- Updated README and walkthrough to describe extras and the simplified simulator limits.
- No `.env` file or API key was added to the ZIP.

## Checks actually run in this build environment
| Check | Result |
|---|---|
| Pure cricket rules + extras tests | PASS — 15 tests |
| Python bytecode compilation | PASS |
| JavaScript syntax (`node --check static/app.js`) | PASS |
| ZIP integrity and secret scan | To be checked after packaging |
| Live Flask/API/auth integration | NOT RUN — Flask/Flask-Sock missing; pip install blocked by unavailable network/DNS |
| MongoDB persistence/indexes | NOT RUN — no MongoDB service |
| WebSocket replay/reconnect/50-client test | NOT RUN — no running app/database |
| Gemini API behavior | NOT RUN — no API key or outbound network |
| Browser desktop/mobile visual test | NOT RUN — no browser automation/runtime |
| Deployment smoke test | NOT RUN — no deployment target/credentials |

## Known limitations
1. WebSocket subscribers and chat rate-limit state are process-local. The Procfile uses
   one Gunicorn worker. Redis Pub/Sub and shared rate limiting are not implemented.
2. The simulator is synthetic, not a real score feed or a complete Laws-of-Cricket engine.
   Advanced dismissals, free-hit rules and penalty-run edge cases are not implemented.
3. Gemini requires a valid `GEMINI_API_KEY`, network access, model availability and quota.
   Deterministic commentary is used if Gemini is absent/unavailable. Local moderation is
   a limited fallback, not comprehensive moderation.
4. Ask the Match supports a defined set of stored-stat questions, not arbitrary cricket Q&A.
5. There is no measured evidence for 100,000 concurrent users. The load script is a smoke
   test, not a sustained capacity benchmark.
6. The live contract suite requires dependencies, MongoDB and a running application.

## Five pre-submission checks
1. Create `.env` locally from `.env.example`, use a private JWT secret, and optionally add
   your own Gemini API key. Never place `.env` in the submission ZIP.
2. Start MongoDB and Flask; verify `/api/health` returns HTTP 200.
3. Verify first registration is admin and a later registration is fan; verify only admin
   can call the simulator endpoint.
4. Observe wides/no-balls/byes/leg-byes and confirm score, extras and legal overs agree.
   Reconnect a WebSocket and check sequence continuity.
5. Run the live contract suite and optional load smoke test against your actual deployment.
