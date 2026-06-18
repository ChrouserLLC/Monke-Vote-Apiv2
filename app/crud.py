"""
crud.py - All database read/write operations.

Keeps routers thin and logic testable in isolation.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models import Poll, Vote
from app.schemas import CreatePollRequest, VoteRequest


# ---------------------------------------------------------------------------
# Poll helpers
# ---------------------------------------------------------------------------

def get_polls(
    db: Session,
    title_id: str,
    include_inactive: bool = False,
) -> list[Poll]:
    """
    Return polls for a given TitleId, newest first.
    If include_inactive is False, also auto-expire polls whose end_time has passed.
    """
    query = db.query(Poll).filter(Poll.title_id == title_id)

    if not include_inactive:
        query = query.filter(Poll.is_active == True)  # noqa: E712

    polls = query.order_by(desc(Poll.id)).all()

    # Auto-expire: mark polls past end_time as inactive
    changed = False
    for poll in polls:
        if poll.end_time and datetime.now(timezone.utc) > poll.end_time and poll.is_active:
            poll.is_active = False
            changed = True

    if changed:
        db.commit()
        # Re-fetch if we need only active ones
        if not include_inactive:
            polls = [p for p in polls if p.is_active]

    return polls


def get_poll_by_id(db: Session, poll_id: int) -> Optional[Poll]:
    """Fetch a single poll by its integer PK."""
    return db.query(Poll).filter(Poll.id == poll_id).first()


def create_poll(db: Session, request: CreatePollRequest) -> Poll:
    """
    Create a new poll.
    Optionally deactivates all existing active polls for the same TitleId first.
    """
    if request.DeactivateExisting:
        db.query(Poll).filter(
            Poll.title_id == request.TitleId,
            Poll.is_active == True,  # noqa: E712
        ).update({"is_active": False})
        db.flush()

    poll = Poll(
        title_id=request.TitleId,
        question=request.Question,
        vote_options=request.VoteOptions,
        end_time=request.EndTime,
        vote_counts_per_option=[0, 0],
        prediction_counts_per_option=[0, 0],
    )
    db.add(poll)
    db.commit()
    db.refresh(poll)
    return poll


def deactivate_poll(db: Session, poll_id: int) -> Optional[Poll]:
    """Manually deactivate a poll by ID."""
    poll = get_poll_by_id(db, poll_id)
    if poll:
        poll.is_active = False
        db.commit()
        db.refresh(poll)
    return poll


# ---------------------------------------------------------------------------
# Vote helpers
# ---------------------------------------------------------------------------

def get_existing_vote(db: Session, playfab_id: str, poll_id: int) -> Optional[Vote]:
    """Return an existing vote for this (player, poll) pair, or None."""
    return (
        db.query(Vote)
        .filter(Vote.playfab_id == playfab_id, Vote.poll_id == poll_id)
        .first()
    )


def cast_vote(db: Session, poll: Poll, request: VoteRequest) -> tuple[Vote, Poll]:
    """
    Cast a vote (or prediction) for a player on a poll.

    Rules:
    - A player can vote OR predict, but not both on the same poll.
      (They get one row in the votes table per poll.)
    - Raises ValueError on duplicate or invalid input.

    Returns the new Vote and the refreshed Poll.
    """
    existing = get_existing_vote(db, request.PlayFabId, poll.id)
    if existing:
        raise ValueError(
            f"Player {request.PlayFabId!r} has already voted on poll {poll.id}."
        )

    if request.OptionIndex not in (0, 1):
        raise ValueError(f"OptionIndex must be 0 or 1, got {request.OptionIndex}.")

    # Persist the vote record
    vote = Vote(
        playfab_id=request.PlayFabId,
        poll_id=poll.id,
        option_index=request.OptionIndex,
        is_prediction=request.IsPrediction,
        oculus_id=request.OculusId or None,
        user_platform=request.UserPlatform or None,
        user_nonce=request.UserNonce or None,
    )
    db.add(vote)

    # Update aggregate counters on the poll
    if request.IsPrediction:
        poll.prediction_count += 1
        counts = poll.prediction_counts_per_option
        counts[request.OptionIndex] += 1
        poll.prediction_counts_per_option = counts
    else:
        poll.vote_count += 1
        counts = poll.vote_counts_per_option
        counts[request.OptionIndex] += 1
        poll.vote_counts_per_option = counts

    db.commit()
    db.refresh(poll)
    db.refresh(vote)
    return vote, poll
