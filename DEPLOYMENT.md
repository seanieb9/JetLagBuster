# JetLagBuster - Vercel Deployment Guide

## Prerequisites

- GitHub account
- Vercel account (free tier works)
- Supabase account (free tier works)

---

## Step 1: Set Up Supabase Database

1. Go to [supabase.com](https://supabase.com) and create a new project
2. Wait for the project to initialize
3. Go to **SQL Editor** and run the migration:

```sql
-- Copy contents from: supabase/migrations/001_initial_schema.sql
```

4. Get your connection string:
   - Go to **Settings** → **Database** → **Connection string** → **URI**
   - Copy the string (looks like: `postgresql://postgres:PASSWORD@db.xxx.supabase.co:5432/postgres`)

---

## Step 2: Deploy to Vercel

### Option A: Deploy via Vercel Dashboard

1. Push code to GitHub:
```bash
git add .
git commit -m "Initial commit"
git push origin main
```

2. Go to [vercel.com](https://vercel.com)
3. Click **Add New** → **Project**
4. Import your GitHub repository
5. Configure environment variables:
   - `DATABASE_URL` = your Supabase connection string
   - `AVIATIONSTACK_API_KEY` = your API key (optional, uses mock data without it)
6. Click **Deploy**

### Option B: Deploy via Vercel CLI

```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Deploy (from project root)
vercel

# Set environment variables
vercel env add DATABASE_URL
vercel env add AVIATIONSTACK_API_KEY

# Deploy to production
vercel --prod
```

---

## Step 3: Verify Deployment

1. Visit your Vercel URL (e.g., `https://jetlagbuster.vercel.app`)
2. Test the API: `https://your-app.vercel.app/api/health`
3. Create a test trip to verify database connection

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | Supabase PostgreSQL connection string |
| `AVIATIONSTACK_API_KEY` | No | Flight data API key (uses mock data if not set) |

---

## Project Structure

```
jetlagbuster/
├── frontend/          # React frontend (built by Vercel)
├── api/
│   ├── index.py       # Serverless FastAPI backend
│   └── requirements.txt
├── supabase/
│   └── migrations/    # Database schema
├── vercel.json        # Vercel configuration
└── .gitignore
```

---

## Troubleshooting

### "Database not configured" error
- Check that `DATABASE_URL` is set in Vercel environment variables
- Ensure the connection string starts with `postgresql://` (not `postgres://`)

### Flight search not working
- Without `AVIATIONSTACK_API_KEY`, only mock flights work (SQ21, SQ22, BA178, UA100, QF11, CX880)
- Get a free key at [aviationstack.com](https://aviationstack.com)

### Build fails
- Check Vercel build logs
- Ensure all dependencies are in `api/requirements.txt`

---

## Local Development

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

---

## Free Tier Limits

| Service | Limit |
|---------|-------|
| Vercel | 100GB bandwidth/month, serverless functions |
| Supabase | 500MB database, 2GB bandwidth |
| AviationStack | 100 requests/month |
