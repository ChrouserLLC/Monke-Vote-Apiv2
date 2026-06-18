"""
polls.py - Public API routes consumed by the Unity MonkeVoteController.

Endpoints:
  POST /api/FetchPoll  — fetch available polls for a TitleId
  POST /api/Vote       — cast a vote or prediction on a poll
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    FetchPollRequest,
    FetchPollsResponse,
    VoteRequest,
    VoteResponse,
)
from app import crud
from app.utils.playfab import validate_ticket

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["polls"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _poll_to_fetch_response(poll) -> FetchPollsResponse:
    """Map a Poll ORM object to a FetchPollsResponse schema."""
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
# POST /api/FetchPoll
# ---------------------------------------------------------------------------

@router.post(
    "/FetchPoll",
    response_model=list[FetchPollsResponse],
    summary="Fetch polls for a title",
    description=(
        "Returns all polls for the given TitleId, newest first. "
        "Pass IncludeInactive=true to also receive closed polls."
    ),
)
async def fetch_poll(
    body: FetchPollRequest,
    db: Session = Depends(get_db),
):
    # Validate the PlayFab ticket — non-blocking dev fallback handled inside
    valid, reason = await validate_ticket(body.TitleId, body.PlayFabId, body.PlayFabTicket)
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid PlayFab session ticket: {reason}",
        )

    polls = crud.get_polls(db, title_id=body.TitleId, include_inactive=body.IncludeInactive)
    return [_poll_to_fetch_response(p) for p in polls]


# ---------------------------------------------------------------------------
# POST /api/Vote
# ---------------------------------------------------------------------------

@router.post(
    "/Vote",
    response_model=VoteResponse,
    summary="Cast a vote or prediction",
    description=(
        "Records a player's vote (or prediction) on a poll. "
        "Each player may cast exactly one vote per poll. "
        "Returns the updated poll state so Unity can refresh the UI immediately."
    ),
)
async def cast_vote(
    body: VoteRequest,
    db: Session = Depends(get_db),
):
    # 1. Validate ticket
    valid, reason = await validate_ticket(body.TitleId, body.PlayFabId, body.PlayFabTicket)
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid PlayFab session ticket: {reason}",
        )

    # 2. Fetch the poll
    poll = crud.get_poll_by_id(db, body.PollId)
    if poll is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Poll {body.PollId} not found.",
        )

    # 3. Check the poll is still active (auto-expires by end_time)
    if not poll.check_active():
        db.commit()  # persist the is_active=False update
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail=f"Poll {body.PollId} is no longer active.",
        )

    # 4. Reject out-of-range option
    if body.OptionIndex >= len(poll.vote_options):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"OptionIndex {body.OptionIndex} is out of range for this poll.",
        )

    # 5. Cast the vote
    try:
        vote, updated_poll = crud.cast_vote(db, poll, body)
    except ValueError as exc:
        # Duplicate vote or invalid option
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    logger.info(
        "Vote cast: player=%s poll=%d option=%d prediction=%s",
        body.PlayFabId, body.PollId, body.OptionIndex, body.IsPrediction,
    )

    return VoteResponse(
        PollId=updated_poll.id,
        Question=updated_poll.question,
        VoteOptions=updated_poll.vote_options,
        VoteCount=updated_poll.vote_count,
        PredictionCount=updated_poll.prediction_count,
        VoteCountsPerOption=updated_poll.vote_counts_per_option,
        PredictionCountsPerOption=updated_poll.prediction_counts_per_option,
        StartTime=updated_poll.start_time,
        EndTime=updated_poll.end_time,
        isActive=updated_poll.is_active,
        YourOptionIndex=vote.option_index,
        YourIsPrediction=vote.is_prediction,
    )
