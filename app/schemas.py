"""
schemas.py - Pydantic v2 request/response models.

These match the exact field names expected by the Unity C# scripts
(MonkeVoteController.cs, MonkeVoteResult.cs, etc.).
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Shared config
# ---------------------------------------------------------------------------

class _BaseSchema(BaseModel):
    model_config = {"from_attributes": True}  # Pydantic v2 ORM mode


# ---------------------------------------------------------------------------
# /api/FetchPoll
# ---------------------------------------------------------------------------

class FetchPollRequest(BaseModel):
    """Body sent by MonkeVoteController when fetching available polls."""
    TitleId: str = Field(..., examples=["1626EA"])
    PlayFabId: str
    PlayFabTicket: str
    IncludeInactive: bool = False


class FetchPollsResponse(_BaseSchema):
    """
    One entry in the array returned by /api/FetchPoll.
    Field names are PascalCase to match Unity JsonUtility deserialization.
    """
    PollId: int
    Question: str
    VoteOptions: list[str] = Field(..., min_length=2, max_length=2)
    VoteCount: int
    PredictionCount: int
    # Per-option breakdown (handy for result bars in Unity UI)
    VoteCountsPerOption: list[int] = Field(default_factory=lambda: [0, 0])
    PredictionCountsPerOption: list[int] = Field(default_factory=lambda: [0, 0])
    StartTime: datetime
    EndTime: Optional[datetime] = None
    isActive: bool  # lowercase 'is' matches Unity field name convention

    @field_validator("VoteOptions")
    @classmethod
    def exactly_two_options(cls, v: list[str]) -> list[str]:
        if len(v) != 2:
            raise ValueError("VoteOptions must contain exactly 2 options.")
        return v


# ---------------------------------------------------------------------------
# /api/Vote
# ---------------------------------------------------------------------------

class VoteRequest(BaseModel):
    """Body sent by MonkeVoteController when a player casts a vote."""
    PollId: int
    TitleId: str = Field(..., examples=["1626EA"])
    PlayFabId: str
    OculusId: str = ""
    UserNonce: str = ""
    UserPlatform: str = ""
    OptionIndex: int = Field(..., ge=0, le=1)  # Only 0 or 1 for two-option polls
    IsPrediction: bool = False
    PlayFabTicket: str


class VoteResponse(_BaseSchema):
    """
    Returned after a successful vote — mirrors FetchPollsResponse so Unity
    can update the local poll state without an extra fetch.
    """
    PollId: int
    Question: str
    VoteOptions: list[str]
    VoteCount: int
    PredictionCount: int
    VoteCountsPerOption: list[int]
    PredictionCountsPerOption: list[int]
    StartTime: datetime
    EndTime: Optional[datetime] = None
    isActive: bool
    # Echoes back what this player voted so UI can show their selection
    YourOptionIndex: int
    YourIsPrediction: bool


# ---------------------------------------------------------------------------
# /admin/create-poll
# ---------------------------------------------------------------------------

class CreatePollRequest(BaseModel):
    """Admin endpoint — create a new poll manually."""
    TitleId: str = Field(default="1626EA", examples=["1626EA"])
    Question: str = Field(..., min_length=3, max_length=512)
    VoteOptions: list[str] = Field(..., min_length=2, max_length=2)
    EndTime: Optional[datetime] = None
    # If True, deactivates all currently active polls for this TitleId first
    DeactivateExisting: bool = True
    # Simple shared secret — set ADMIN_SECRET env var in production
    AdminSecret: str


class CreatePollResponse(_BaseSchema):
    """Confirmation returned after poll creation."""
    PollId: int
    Question: str
    VoteOptions: list[str]
    StartTime: datetime
    EndTime: Optional[datetime] = None
    isActive: bool


# ---------------------------------------------------------------------------
# Error envelope
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None
