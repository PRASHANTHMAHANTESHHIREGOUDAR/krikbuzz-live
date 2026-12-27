# Submission smoke-test checklist

Complete these checks against the actual hosted URL before submitting. The project ZIP alone does not prove that the deployed link is healthy.

## Local setup

- [ ] MongoDB is running or `MONGO_URI` points to a reachable MongoDB database.
- [ ] `.env` exists locally and has a private `JWT_SECRET`.
- [ ] `GEMINI_API_KEY` is your own key if you want Gemini responses; never commit or share `.env`.
- [ ] `python app.py` starts without a traceback.
- [ ] Open `/` and confirm the dashboard loads.
- [ ] Open `/api/health` and confirm `{"status":"ok"}`.
- [ ] Open `/manifest.json` and `/sw.js`; both should return HTTP 200.

## Live product checks

- [ ] Score, overs and run rate change as the simulator produces deliveries.
- [ ] A wide/no-ball adds runs but does not increase the legal-ball count.
- [ ] Ball feed and scoreboard are consistent after an innings transition.
- [ ] Sign up with a fresh account; the first account is admin and later accounts are fans.
- [ ] Log out and log in again.
- [ ] A fan cannot call the simulate endpoint (expect HTTP 403).
- [ ] Make a prediction before the over starts; a second prediction for that over is rejected.
- [ ] Wait for the over to finish and check that leaderboard points update.
- [ ] Send ordinary chat; send more than five messages quickly and confirm HTTP 429.
- [ ] Send a known abusive phrase and confirm HTTP 422.
- [ ] Ask current score and top scorer; ask for weather and confirm the app refuses unsupported data.
- [ ] Open the same match in a second browser/device and check that both receive a new ball.
- [ ] Disconnect one browser, wait for a few balls, reconnect and confirm it catches up.
- [ ] Test on a phone-sized viewport.
- [ ] Grant notification permission and test a wicket alert if the browser supports it.
- [ ] Test offline cached shell only after the app has been loaded once online.

## Tests

- [ ] Run `python -m unittest discover -s tests -p "test_rules.py" -v`.
- [ ] With MongoDB and the server running, run `python -m unittest discover -s tests -p "test_contract.py" -v`.
- [ ] Save the actual test output; do not claim the 50-client test passed unless it passed.

## Deployment cautions

- Use a host that supports persistent WebSocket connections.
- Run a single app process for this prototype. Multiple workers/instances need shared pub/sub and shared rate limiting.
- Keep `.env` out of the ZIP, Git and screenshots. Use the host's secret/environment settings.
- This match is synthetic demo data, not official live cricket data.
- The momentum percentage is a heuristic, not a trained win-probability model.
