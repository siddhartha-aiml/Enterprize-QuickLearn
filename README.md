# Quarks Pulse — Dual-Track AI & Data Learning Feed

Mobile-first swipeable carousel learning feed tailored for both **Individual Contributors (`IC`)** and **Tech & AI Leaders (`Leader`)**.

## Architecture

- **Caddy (`caddy`)**: Reverse proxy routing `/` to the active React Web App, `/api/*` to FastAPI, and `/media/*` to locally rendered slide PNGs (auto-SSL via Let's Encrypt in production).
- **React Web App (`webapp/`, active `web` service, Port 3000)**: Modern responsive React + Vite + Tailwind studio workspace with sidebar topic navigation, instant search (`/`), `IC Technical` / `Leader Brief` track switch, Visual Grid & Focus Stream layouts, fullscreen Deck Reader modal with keyboard shortcuts, depth calibration, bookmarks library, and dwell telemetry.
- **Mobile-First Next.js App (`frontend/`, preserved under `--profile mobile`)**: Original centered 480 px mobile-style feed preserved intact; optionally run side-by-side via `docker compose --profile mobile up -d`.
- **FastAPI Service (`api`, Port 8000)**: Serves the 60/25/15 `pgvector`-ranked feed, cold-start centroid profiles, EMA online preference updates, per-topic depth calibration, bookmarks, and admin ingestion triggers.
- **PostgreSQL 16 + `pgvector` (`db`, Port 5432)**: Stores profiles, posts, 768-dim HNSW vector embeddings, slides, and append-only interaction logs.
- **Content Worker (`worker`, Port 8001)**: APScheduler (daily 2:00 AM IST) + internal trigger endpoint that ingests arXiv & engineering blogs, structures dual-track carousels via Gemini 2.5 Flash, renders 1080×1350 PNG slides via Playwright + Jinja2, uploads to local storage or Cloudflare R2, and embeds into PostgreSQL.

## Local Docker Deployment

1. Review `.env` (already pre-configured for local Docker testing with `STORAGE_BACKEND=local` and `SEED_ON_EMPTY=true`).
2. Start the full stack:
   ```bash
   docker compose up -d --build
   ```
3. Open **http://localhost:8090** in your browser.
   - On first boot, the worker automatically renders 24 dual-track curated posts (96 PNG slides at 1080×1350 px) via Playwright so you can test both `IC` and `Leader` tracks immediately.

### Trigger Live Content Ingestion (Optional)
Add your `GEMINI_API_KEY` to `.env`, restart `worker`, and trigger on demand:
```bash
curl -X POST http://localhost:8090/api/v1/admin/ingest \
  -H "Content-Type: application/json" \
  -H "X-Admin-Key: quarks_local_admin_key" \
  -d '{"mode":"ingest","max_sources":3}'
```

## Cloud VPS Deployment (Ubuntu 24.04 LTS)

1. Update `.env`:
   - Set strong `DB_PASSWORD`, `DATABASE_URL`, and `ADMIN_API_KEY`
   - Set `DOMAIN=pulse.yourdomain.com`
   - Set `GEMINI_API_KEY=...`
   - Set `STORAGE_BACKEND=r2` and populate `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME`, `R2_PUBLIC_URL`
2. Deploy with the production override (binds ports 80 & 443 with Caddy auto-SSL and VPS memory limits):
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
   ```
