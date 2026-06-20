# Monke Vote API v2

> **Made by Validation with love &lt;3** | AI assistance by [ChatGPT](https://chat.openai.com)

A public, self-hostable FastAPI backend for voting and prediction polls — built for Gorilla Tag fan games and consumed by `MonkeVoteController.cs` in Unity.

---

## ✨ What it does

- Players **vote** on binary polls (two options) authenticated via PlayFab session tickets.
- Players can also cast a **prediction** vote on the same poll.
- Admins create and manage polls via a secret-protected admin API.
- A live **status page** at `/` shows whether the API is online or offline.

---

## 📁 Project Structure

```
monke-vote-apiv2/
├── api/
│   └── index.py          # Vercel serverless entry point (Mangum wrapper)
├── app/
│   ├── main.py           # FastAPI app, CORS, router registration, status page
│   ├── database.py       # SQLAlchemy engine + session factory
│   ├── models.py         # ORM: Poll, Vote
│   ├── schemas.py        # Pydantic v2 request/response models
│   ├── crud.py           # DB operations
│   ├── routers/
│   │   ├── polls.py      # POST /api/FetchPoll, POST /api/Vote
│   │   └── admin.py      # POST /admin/create-poll, etc.
│   └── utils/
│       └── playfab.py    # PlayFab session ticket validation
├── vercel.json
├── requirements.txt
└── README.md
```

---

## 🚀 Deploy to Vercel (recommended — free)

### Step 1 — Fork or clone this repo

```bash
git clone https://github.com/ChrouserLLC/Monke-Vote-Apiv2.git
cd Monke-Vote-Apiv2
```

### Step 2 — Set up a free Postgres database

Use any of these (all have free tiers):

| Service | URL |
|---------|-----|
| [Neon](https://neon.tech) | Recommended — generous free tier |
| [Supabase](https://supabase.com) | Full Postgres + dashboard |
| [Railway](https://railway.app) | Easy setup |

Copy the **connection string** — it looks like:
```
postgresql://user:password@host/dbname
```

### Step 3 — Deploy to Vercel

1. Go to [vercel.com](https://vercel.com) and sign in (GitHub login works).
2. Click **"Add New Project"** → Import your forked repo.
3. Under **Environment Variables**, add:

| Variable | Value |
|----------|-------|
| `DATABASE_URL` | Your Postgres connection string from Step 2 |
| `ADMIN_SECRET` | A strong secret you make up (e.g. `my-super-secret-123`) |
| `PLAYFAB_SECRET_KEY` | Your PlayFab Server secret key (leave blank for dev/testing) |
| `ALLOWED_ORIGINS` | `*` for public, or comma-separated origins like `https://mygame.com` |

4. Click **Deploy**. Vercel will build and deploy automatically.
5. Visit your deployment URL — you'll see the **status page** at `/`.

### Step 4 — Verify it works

- `/` → Status page (online/offline indicator with image)
- `/docs` → Swagger UI to test all endpoints
- `/health` → Raw JSON health check

---

## 💻 Local Development

```bash
# 1. Create and activate virtualenv
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run (SQLite used automatically if DATABASE_URL is not set)
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000 for the status page, or http://localhost:8000/docs for Swagger.

### Environment variables

Create a `.env` file (never commit it):

```env
DATABASE_URL=postgresql://user:pass@host/dbname
ADMIN_SECRET=your-strong-secret
PLAYFAB_SECRET_KEY=your-playfab-server-key
ALLOWED_ORIGINS=*
```

> If `PLAYFAB_SECRET_KEY` is not set, ticket validation is skipped (dev mode). Always set it in production!

---

## 🔌 API Reference

### `POST /api/FetchPoll`

Fetch active polls for a TitleId.

```json
{
  "TitleId": "63FDD",
  "PlayFabId": "ABCDEF123456",
  "PlayFabTicket": "your-session-ticket",
  "IncludeInactive": false
}
```

Returns an array of poll objects.

---

### `POST /api/Vote`

Cast a vote or prediction.

```json
{
  "PollId": 1,
  "TitleId": "63FDD",
  "PlayFabId": "ABCDEF123456",
  "OptionIndex": 0,
  "IsPrediction": false,
  "PlayFabTicket": "your-session-ticket",
  "OculusId": "",
  "UserNonce": "",
  "UserPlatform": "Quest"
}
```

Returns the updated poll + `YourOptionIndex` / `YourIsPrediction`.

**Errors:**
| HTTP | Meaning |
|------|---------|
| 401  | Invalid PlayFab ticket |
| 404  | Poll not found |
| 409  | Already voted |
| 410  | Poll is closed |
| 422  | Invalid OptionIndex |

---

### `POST /admin/create-poll`

```json
{
  "TitleId": "63FDD",
  "Question": "Who wins?",
  "VoteOptions": ["Big Monke", "Small Monke"],
  "EndTime": null,
  "DeactivateExisting": true,
  "AdminSecret": "your-admin-secret"
}
```

### `POST /admin/deactivate-poll`

```json
{ "PollId": 1, "AdminSecret": "your-admin-secret" }
```

### `POST /admin/polls`

```json
{ "TitleId": "63FDD", "IncludeInactive": true, "AdminSecret": "your-admin-secret" }
```

---

## 🎮 Unity Integration

In your `MonkeVoteController.cs`:

1. Call `POST /api/FetchPoll` on scene load.
2. Call `POST /api/Vote` when a player selects an option.
3. Use `VoteCountsPerOption` to drive result bar widths.
4. Handle HTTP 409 (already voted) — show their previous choice.
5. Handle HTTP 410 (poll closed) — hide the vote UI.

---

## 🔒 Security Checklist

- [x] PlayFab ticket validated server-side (`PLAYFAB_SECRET_KEY`)
- [x] Admin endpoints behind shared secret (`ADMIN_SECRET`)
- [x] Duplicate vote prevented at app + DB level
- [x] Input validation via Pydantic
- [x] CORS configurable per deployment
- [ ] Rate limiting — add `slowapi` if needed
- [ ] HTTPS — enforced automatically by Vercel

---

## 📜 Credits

**Made by Validation with love &lt;3**  
AI assistance by [ChatGPT](https://chat.openai.com) (OpenAI)

---

## 📄 License

MIT — free to use, fork, and modify.
