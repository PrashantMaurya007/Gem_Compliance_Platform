# Deployment

The demo is hosted at https://gem-compliance.apps.grok.bot. For a self-hosted instance, use Docker.

## Hosted demo

The demo console is served by the FastAPI app. It does not need a Gemini key: extraction falls back to regex, and the UI can run the built-in sample scenarios.

Optional secrets, if you want them on the hosted app:

| Variable | Purpose |
| --- | --- |
| `GOOGLE_API_KEY` | Enables Gemini extraction. Get a key from [Google AI Studio](https://aistudio.google.com/app/apikey). |
| `API_KEY` | Protects `/verify/*` and `/mock-records/*`. Leave unset for a public recruiter demo. |

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Then open http://localhost:8000/ui/.

The container reads mock registries from `mock_portal_data/` and serves the console from `static/`. Pass secrets as environment variables; do not copy a real `.env` into the image.

## Health check

`GET /health` should return `"status": "healthy"` and show that the three mock registries loaded.
