# Deploying AgentCrash for other people

The local demo works as-is. To let **other people** use it over the internet, use this checklist.

## 1. What the local version is

- Single user, no login
- SQLite file on disk
- Debugger state shared by everyone connected
- Meant for `localhost` / trusted network

That is perfect for a hackathon demo. It is **not** a multi-tenant production service yet.

## 2. What I added for deployment

| Feature | How to turn it on |
|---|---|
| API key authentication | `AGENTCRASH_API_KEY=your-long-random-key` |
| Restrict browser origins | `AGENTCRASH_ALLOWED_ORIGINS=https://yourdomain.com` |
| Secret redaction | On by default (`AGENTCRASH_REDACT=1`) |
| Bind to all interfaces | `HOST=0.0.0.0` (Docker sets this) |
| Configurable port | `PORT=8000` |

If `AGENTCRASH_API_KEY` is unset, behaviour is exactly the local demo — nothing breaks.

The browser asks for the key once and stores it in `localStorage`.

## 3. Deploy with Docker (recommended)

```bash
docker build -t agentcrash .
docker run -p 8000:8000 \
  -e AGENTCRASH_API_KEY="a-long-random-secret" \
  -e AGENTCRASH_ALLOWED_ORIGINS="https://yourdomain.com" \
  -v agentcrash_data:/app/backend/data \
  agentcrash
```

Open `https://yourdomain.com`. Use the same key in the browser prompt.

## 4. Free hosting options

| Host | What to do |
|---|---|
| **Render / Railway / Fly.io** | Connect GitHub repo, add Dockerfile, set env vars above, add persistent volume for `/app/backend/data` |
| **Hugging Face Spaces** | Docker SDK, same env vars |
| **Small VPS** | `docker run` as above + Caddy/Nginx for HTTPS |

Always use **HTTPS** in production.

## 5. Before you go public

- [ ] Set a long random `AGENTCRASH_API_KEY`
- [ ] Restrict `AGENTCRASH_ALLOWED_ORIGINS`
- [ ] Keep `AGENTCRASH_REDACT=1`
- [ ] Add a persistent volume so traces survive restarts
- [ ] Put it behind HTTPS
- [ ] Remove or rate-limit demo reset endpoints (`/api/demo/*`) if you don't want public users resetting data
- [ ] Decide on retention: delete old SQLite traces regularly

## 6. What is still missing for large-scale production

Be honest if judges ask:

- No per-user accounts or teams yet
- No per-user debugger session isolation (only one live lab run at a time)
- No distributed tracing backend (SQLite is single-node)
- No audit log or RBAC
- No billing

These are roadmap items, not blockers for the hackathon demo.

## 7. One-line answer for judges

> "It runs locally today for zero cost. I've added optional API-key auth, CORS control and secret redaction, plus a Dockerfile, so it can be deployed to a free host in minutes. Full multi-tenancy is the next step."
