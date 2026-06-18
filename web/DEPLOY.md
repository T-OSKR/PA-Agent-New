# PA-Agent Web — Vercel Deployment

## Environment variables

Set these in Vercel dashboard → Project → Settings → Environment Variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `API_TOKEN` | Your secret access token | `openssl rand -hex 16` |
| `SESSION_SECRET` | 32+ char secret for iron-session | `openssl rand -hex 16` |
| `GITHUB_TOKEN` | GitHub PAT with `repo` scope | `ghp_...` |
| `GITHUB_REPO` | `owner/repo` | `Abhinav-143x/PA-Agent` |
| `NEXT_PUBLIC_APP_URL` | Your Vercel app URL | `https://pa-agent.vercel.app` |

## Live URL

**Production:** https://web-theta-nine-88.vercel.app

1. Push this repo to GitHub (already done)
2. Go to vercel.com → New Project → Import `PA-Agent`
3. Set **Root Directory** to `web`
4. Add all environment variables above
5. Deploy

Every push to `main` auto-deploys.

## Local development

```bash
cd web
cp .env.local.example .env.local
# Fill in .env.local with your values
npm install
npm run dev
```

Open http://localhost:3000
