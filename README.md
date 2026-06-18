# Monke Vote API

FastAPI backend for the **Gorilla Tag fan game** voting/prediction system.  
Consumed by `MonkeVoteController.cs` in Unity.

---

## Project Structure

```
monke-vote-api/
├── api/
│   └── index.py          # Vercel serverless entry point (Mangum wrapper)
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI app, CORS, router registration, lifespan
│   ├── database.py       # SQLAlchemy engine + session factory
│   ├── models.py         # ORM: Poll, Vote
│   ├── schemas.py        # Pydantic v2 request/response models
│   ├── crud.py           # DB operations (no logic in routers)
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

## Local Development

### 1. Install dependencies

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Run the server

```bash
uvicorn app.main:app --reload --port 8000
```

Swagger UI: http://localhost:8000/docs

### 3. Environment variables (optional for local dev)

| Variable              | Default                  | Description                                      |
|-----------------------|--------------------------|--------------------------------------------------|
| `DATABASE_URL`        | `sqlite:///./monke_vote.db` | SQLAlchemy connection string                  |
| `ADMIN_SECRET`        | `change-me-in-production`| Secret for admin endpoints                       |
| `PLAYFAB_SECRET_KEY`  | _(empty)_                | PlayFab Server API secret. If unset, validation is skipped (dev mode). |
| `ALLOWED_ORIGINS`     | `*`                      | Comma-separated CORS origins                     |

Create a `.env` file (never commit it) and load with `python-dotenv` or set directly:

```env
ADMIN_SECRET=super-secret-key
PLAYFAB_SECRET_KEY=your-playfab-server-key
```

---

## API Reference

### POST `/api/FetchPoll`

Fetch polls for a TitleId. Returns newest first.

**Request:**
```json
{
  "TitleId": "63FDD",
  "PlayFabId": "ABCDEF123456",
  "PlayFabTicket": "session-ticket-string",
  "IncludeInactive": false
}
```

**Response:** `Array of FetchPollsResponse`
```json
[
  {
    "PollId": 1,
    "Question": "Best banana?",
    "VoteOptions": ["Yellow", "Green"],
    "VoteCount": 42,
    "PredictionCount": 7,
    "VoteCountsPerOption": [30, 12],
    "PredictionCountsPerOption": [5, 2],
    "StartTime": "2024-12-25T00:00:00Z",
    "EndTime": null,
    "isActive": true
  }
]
```

---

### POST `/api/Vote`

Cast a vote or prediction. Returns updated poll state.

**Request:**
```json
{
  "PollId": 1,
  "TitleId": "63FDD",
  "PlayFabId": "ABCDEF123456",
  "OculusId": "oculus-id-optional",
  "UserNonce": "nonce-optional",
  "UserPlatform": "Quest",
  "OptionIndex": 0,
  "IsPrediction": false,
  "PlayFabTicket": "session-ticket-string"
}
```

**Response:** `VoteResponse` — same fields as FetchPollsResponse plus:
```json
{
  "YourOptionIndex": 0,
  "YourIsPrediction": false
}
```

**Error codes:**
| HTTP | Meaning |
|------|---------|
| 401  | Invalid PlayFab ticket |
| 404  | Poll not found |
| 409  | Already voted on this poll |
| 410  | Poll is no longer active |
| 422  | Invalid OptionIndex |

---

### POST `/admin/create-poll`

Create a new poll. Requires `AdminSecret`.

```json
{
  "TitleId": "63FDD",
  "Question": "Who would win in a fight?",
  "VoteOptions": ["Big Monke", "Small Monke"],
  "EndTime": "2025-01-01T00:00:00Z",
  "DeactivateExisting": true,
  "AdminSecret": "your-admin-secret"
}
```

### POST `/admin/deactivate-poll`

```json
{ "PollId": 1, "AdminSecret": "your-admin-secret" }
```

### POST `/admin/polls`

List all polls (including inactive).

```json
{ "TitleId": "63FDD", "IncludeInactive": true, "AdminSecret": "your-admin-secret" }
```

---

## Vercel Deployment

### 1. Add Vercel secrets

```bash
vercel secrets add monke_vote_admin_secret "your-strong-secret"
vercel secrets add monke_vote_playfab_secret "your-playfab-server-key"
vercel secrets add monke_vote_allowed_origins "https://your-game-origin.com"
# For SQLite on Vercel (ephemeral /tmp — data resets on cold start):
# Leave monke_vote_database_url unset, or point to Postgres/PlanetScale for persistence
```

> **Persistence note:** Vercel's filesystem is ephemeral. For a real deployment use a
> hosted Postgres (e.g. [Supabase](https://supabase.com), [Railway](https://railway.app),
> [Neon](https://neon.tech)) and set `DATABASE_URL` to the postgres connection string.
> SQLAlchemy supports Postgres with zero code changes — just swap the URL and add
> `psycopg2-binary` to requirements.txt.

### 2. Deploy

```bash
vercel --prod
```

---

## Unity Integration Notes

Your `MonkeVoteController.cs` should:

1. Call `POST /api/FetchPoll` on scene load to populate the vote machine.
2. Call `POST /api/Vote` when a player selects an option.
3. Use the `VoteCountsPerOption` arrays to drive the result bar widths in `MonkeVoteResult.cs`.
4. Handle HTTP 409 (already voted) gracefully — show the player their previous selection.
5. Handle HTTP 410 (poll closed) by hiding the vote UI.

The `YourOptionIndex` + `YourIsPrediction` fields in `VoteResponse` let you highlight
the player's choice without a second fetch.

---

## Security Checklist

- [x] PlayFab ticket validated server-side (set `PLAYFAB_SECRET_KEY`)
- [x] Admin endpoints behind shared secret (set `ADMIN_SECRET`)
- [x] Duplicate vote prevented at both app and DB level (`UniqueConstraint`)
- [x] Input validation via Pydantic (OptionIndex must be 0 or 1, options exactly 2)
- [x] CORS restricted to known origins in production (`ALLOWED_ORIGINS`)
- [ ] Rate limiting — add `slowapi` if you need per-IP throttling
- [ ] HTTPS — enforced automatically by Vercel
