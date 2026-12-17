# FanMate V1

FanMate is a fictional demo. The scenario API is public and read-only. Run
progress lives only in the current browser tab and resets on refresh; there
are no accounts, databases, app secrets, or participant telemetry.

## Local preview

Run these commands from the repository root in separate terminals:

```sh
python -m pip install -r backend/requirements.txt
python -m uvicorn api.main:app --app-dir backend --port 8000
```

```sh
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open the URL printed by Vite. Vite proxies relative `/api/` requests to port
8000. BuildIQ uses the same applications through `buildiq.preview.json`.
`GET /api/health` returns `200 {"status":"ok"}` when FastAPI is running, even
without a frontend build. It is not the public deployment readiness check.

## Package and launch

Build React and package its **entire** `dist` directory, including the generated
`.vite/manifest.json`, with FastAPI and the versioned fixture. Keep `frontend/`
and `backend/` as siblings; the service locates the build and fixture relative
to the Python modules, not the launch directory. Do not commit the generated
build to Git.

```sh
npm --prefix frontend ci
npm --prefix frontend run build
mkdir -p backend/build
tar --exclude='__pycache__' -czf backend/build/fanmate-release.tar.gz \
  backend/api backend/fixtures/northbank.v1.json backend/requirements.txt \
  frontend/dist
```

On the deployment host, extract the archive into the service root. Run the
following from that root, using the managed platform's `PORT` if supplied:

```sh
python -m pip install -r backend/requirements.txt
python -m uvicorn api.main:app --app-dir backend --host 0.0.0.0 \
  --port "${PORT:-8000}" --no-access-log
```

Expose one public origin through managed HTTPS. FastAPI serves `GET /` and
the generated asset URLs; React reads `/api/v1/scenario` on the same origin.
Unknown paths return 404 rather than the React entry. Configure the provider's
HTTP readiness probe to `GET /health/ready`: expect `200 {"status":"ready"}`
only with a validated startup scenario, the build entry, and readable assets
from the entry and the generated manifest, including indirect dependencies.
Otherwise expect `503 {"status":"unavailable"}`.
Redeploy or restart after replacing the fixture so FastAPI validates it again.

## Logging and pre-session checks

Before public deployment, the deployment owner selects the provider and
records who has administrative and log access, how managed HTTPS and log
protection at rest are configured, what request metadata cannot be disabled
(for example IP address, path, and timestamp), and the shortest supported
retention and the retention actually configured. Disable routine access logs
at the service and provider wherever possible. Keep only sanitized service
errors and managed health-check results where logging is controllable. Do not
log participant actions, identifiers, payloads, locations, or entered details.

Before each session, verify the provider probe is passing and request
`/health/ready` and `/api/v1/scenario` on the public HTTPS origin. In a fresh
browser context, open `/` and confirm that the event home renders, the browser
loads the build assets without errors, and all three flows are reachable:
group reunion, seat swap, and lost and found. Refresh and open a separate tab
to confirm each starts fresh. Hold the session if any check fails.
