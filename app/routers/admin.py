"""
admin.py - Admin-only routes for managing polls.

These are NOT authenticated via PlayFab. Instead they require a shared
secret (ADMIN_SECRET env var). Keep this secret out of client code.

Endpoints:
  POST /admin/create-poll    — create a new poll (optionally closes existing ones)
  POST /admin/deactivate-poll — close a poll by ID
  GET  /admin/polls           — list all polls (for debugging)
"""

import os
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import CreatePollRequest, CreatePollResponse, FetchPollsResponse
from app import crud

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

# Read the admin secret once at startup. Set this env var in Vercel/Railway.
_ADMIN_SECRET = os.getenv("ADMIN_SECRET", "change-me-in-production")


def _check_secret(provided: str):
    """Raise 403 if the provided secret doesn't match."""
    if provided != _ADMIN_SECRET:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin secret.",
        )


def _poll_to_response(poll) -> FetchPollsResponse:
    return FetchPollsResponse(
        PollId=poll.id,
        Question=poll.question,
        VoteOptions=poll.vote_options,
        VoteCount=poll.vote_count,
        PredictionCount=poll.prediction_count,
        VoteCountsPerOption=poll.vote_counts_per_option,
        PredictionCountsPerOption=poll.prediction_counts_per_option,
        StartTime=poll.start_time,
        EndTime=poll.end_time,
        isActive=poll.is_active,
    )


# ---------------------------------------------------------------------------
# POST /admin/create-poll
# ---------------------------------------------------------------------------

@router.post(
    "/create-poll",
    response_model=CreatePollResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new poll",
)
async def create_poll(
    body: CreatePollRequest,
    db: Session = Depends(get_db),
):
    """
    Create a new poll for the given TitleId.

    - Set DeactivateExisting=true (default) to close all current active polls first.
    - Requires AdminSecret to match the ADMIN_SECRET env var.

    Example body:
    ```json
    {
      "TitleId": "63FDD",
      "Question": "Who would win in a fight?",
      "VoteOptions": ["Big Monke", "Small Monke"],
      "EndTime": null,
      "DeactivateExisting": true,
      "AdminSecret": "your-secret-here"
    }
    ```
    """
    _check_secret(body.AdminSecret)

    poll = crud.create_poll(db, body)
    logger.info("Admin created poll id=%d question=%r", poll.id, poll.question)

    return CreatePollResponse(
        PollId=poll.id,
        Question=poll.question,
        VoteOptions=poll.vote_options,
        StartTime=poll.start_time,
        EndTime=poll.end_time,
        isActive=poll.is_active,
    )


# ---------------------------------------------------------------------------
# POST /admin/deactivate-poll
# ---------------------------------------------------------------------------

class DeactivatePollRequest(BaseModel):
    PollId: int
    AdminSecret: str


@router.post(
    "/deactivate-poll",
    response_model=FetchPollsResponse,
    summary="Deactivate an existing poll",
)
async def deactivate_poll(
    body: DeactivatePollRequest,
    db: Session = Depends(get_db),
):
    _check_secret(body.AdminSecret)

    poll = crud.deactivate_poll(db, body.PollId)
    if poll is None:
        raise HTTPException(status_code=404, detail=f"Poll {body.PollId} not found.")

    logger.info("Admin deactivated poll id=%d", poll.id)
    return _poll_to_response(poll)


# ---------------------------------------------------------------------------
# GET /admin/polls
# ---------------------------------------------------------------------------

class _AdminPollsQuery(BaseModel):
    AdminSecret: str
    TitleId: str = "1626EA"
    IncludeInactive: bool = True


@router.post(
    "/polls",
    response_model=list[FetchPollsResponse],
    summary="List all polls (admin)",
)
async def list_all_polls(
    body: _AdminPollsQuery,
    db: Session = Depends(get_db),
):
    _check_secret(body.AdminSecret)
    polls = crud.get_polls(db, title_id=body.TitleId, include_inactive=body.IncludeInactive)
    return [_poll_to_response(p) for p in polls]
