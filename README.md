# Nearby Marketplace

**Live app:** https://nearby-marketplace-six.vercel.app

Ask for what you need in plain words, such as “pharmacies near me” or “cafes in Shibuya”, and see real businesses on a list and a map. All data is live from OpenStreetMap. No API keys are needed.

React 19, TypeScript and Vite on the frontend. FastAPI on Python 3.12 on the backend. Both deploy together as one Vercel project.

## Run locally

You need Git, Node 24 and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads Python 3.12 if it is missing.

**1. Get the code and install**

```bash
git clone https://github.com/shubhamsharma2004/nearby-marketplace.git
cd nearby-marketplace
npm install
uv venv --python 3.12 .venv
uv pip install -r requirements-dev.txt
cp .env.example .env     # optional: every value has a default
```

**2. Start the API** in one terminal, on http://localhost:8000

```bash
npm run dev:api
```

**3. Start the app** in a second terminal, then open http://localhost:5173

```bash
npm run dev
```

Interactive API docs: http://localhost:8000/api/docs

### If something does not start

- **Port 8000 is in use.** Pick another port for the API and point the app at it:
  ```bash
  .venv/bin/uvicorn backend.main:app --reload --port 8002
  API_PROXY=http://127.0.0.1:8002 npm run dev     # in the second terminal
  ```
- **On Windows,** the `npm run` scripts for Python expect macOS or Linux paths. Start the API with `.venv\Scripts\uvicorn backend.main:app --reload --port 8000` instead.
- **After editing `.env`,** restart the API to load the new values.

## Test

| Command | What it covers | Network |
|---|---|---|
| `npm test` | Search, filters, loading, empty and error states | Mocked |
| `npm run test:api` | Endpoints, validation, failure handling, caching | Mocked |
| `npm run test:live` | Place search, then business search | **Real OpenStreetMap APIs** |
| `npm run lint` and `.venv/bin/ruff check .` | Linting | None |

## API

All endpoints are `GET` under `/api/v1`.

**`/location/geocode`**

| Param | Rules |
|---|---|
| `q` | Required, 2 to 200 characters |
| `limit` | 1 to 10, default 5 |

Returns `{ "results": [{ "id", "label", "lat", "lon" }] }`. No match is an empty list, not an error.

**`/nearby/search`**

| Param | Rules |
|---|---|
| `lat`, `lon` | Required |
| `radius` | Metres, 100 to 5000, default 1000 |
| `q` | Keyword or plain-language request, up to 100 characters. Replaces `category` |
| `category` | `food`, `cafe`, `grocery`, `health`, `services`, `lodging` or `shopping`. Omit for all |
| `limit` | 1 to 200, default 100 |

Returns `{ "results": [...], "total", "truncated", "interpretation" }`, nearest first. `interpretation` says how `q` was understood: `label`, extra `text`, `ignored` wishes, and `relaxed` when nothing matched the extra text. Each result has `id`, `name`, `category`, `kind`, `lat`, `lon`, `distance_m`, `address`, `phone`, `website`, `opening_hours` and `source_url`.

**`/health`** returns `{ "status": "ok" }`.

Errors always look like `{ "error": { "code", "message", "details"? } }`:

| Status | Code | Meaning |
|---|---|---|
| 422 | `validation_error` | An input is missing or out of range |
| 502 | `upstream_unavailable` | OpenStreetMap failed |
| 503 | `upstream_rate_limited` | OpenStreetMap is busy; see `Retry-After` |
| 504 | `upstream_timeout` | OpenStreetMap was too slow |

## Architecture

```
src/
  app/                 page composition and providers
  features/
    location/          place search and device location
    search/            what-and-where search bar, filters
    nearby-businesses/ results list and its data
    map/               Leaflet map, loaded on demand
  shared/  config/
api/index.py           Vercel Function entry point
backend/
  main.py              wires everything together
  core/                settings and error handling
  features/
    geocoding/         router -> service -> domain <- client
    nearby_search/     router -> service -> domain <- repository
  shared/              HTTP wrapper, cache, throttle
```

- **Routers** handle HTTP only. **Services** hold the use cases. **Domain** modules define entities and the interfaces services depend on. **Clients and repositories** implement those interfaces for OpenStreetMap.
- `create_app()` accepts a transport, so tests replace the network without patching.
- There is no router library because the app has a single screen.

### How plain-language search works

1. The browser splits the request into what and where. “Near me” uses the device location unless a place is typed.
2. The backend matches the words against a fixed vocabulary of about 40 kinds of business ([keywords.py](backend/features/nearby_search/keywords.py)). Other words narrow the results, or are searched for in names and cuisines.
3. Wishes the map data cannot answer, such as “cheap” or “open now”, are reported to the user rather than silently dropped.

A vocabulary was chosen over an AI model because it is instant, free, predictable and testable. It understands English only and does not correct spelling.

## Deploy to Vercel

1. Import the GitHub repository in Vercel. Every push to `main` then deploys automatically. To deploy without GitHub, run `npx vercel --prod` here.
2. Leave the build settings alone: [vercel.json](vercel.json) sets them.
3. Optionally set `APP_URL` to the deployed URL and `ENVIRONMENT=production`.
4. Check `https://<your-app>/api/v1/health`, then search for a place.

How `vercel.json` works:

- `framework: "vite"` is pinned. Vercel would otherwise detect FastAPI and send every request to Python.
- `/api/*` is rewritten to the single function in `api/index.py`.
- `maxDuration` is 30 seconds, enough for two Overpass mirrors at 12 seconds each.

The frontend and API share an origin, so CORS stays off unless `ALLOWED_ORIGINS` is set.

## Limits to know about

- **Nominatim's [usage policy](https://operations.osmfoundation.org/policies/nominatim/) applies to whoever runs this app.** It allows at most 1 request per second in total, forbids autocomplete and requires attribution. The app searches only on submit, caches results and throttles. The throttle works per function instance, so heavy traffic could still exceed the limit. For real traffic, use a commercial or self-hosted geocoder through `NOMINATIM_BASE_URL`.
- **Overpass and the OSM tile server** are shared, donated services with no uptime guarantee. Both URLs are configurable.
- **Coverage depends on OpenStreetMap contributors.** Some areas list few businesses, and phone numbers or hours may be missing.
- **Caching** uses Vercel's CDN (24 hours for places, 15 minutes for businesses) plus memory in each warm instance. Nothing is stored permanently.

## Privacy and security

- Device location is requested only on click and rounded to about 11 m before it leaves the browser.
- Application logs contain service names and status codes, never coordinates or search text. Hosting access logs may still record request URLs.
- Links from OpenStreetMap are restricted to `http` and `https`, because anyone can edit that data.
