"""
models.py - SQLAlchemy ORM models for Polls and Votes.

Poll  - stores question, options (JSON), timing, and aggregate counts
Vote  - one row per (PlayFabId, PollId) prevents duplicate voting;
        tracks whether the user voted on the main poll or the prediction
"""

import json
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Text, UniqueConstraint, ForeignKey
)
from sqlalchemy.orm import relationship
from app.database import Base


class Poll(Base):
    __tablename__ = "polls"

    id = Column(Integer, primary_key=True, index=True)

    # Human-readable question shown on the vote machine
    question = Column(String(512), nullable=False)

    # Stored as JSON string: ["Option A", "Option B"]
    # Always exactly 2 options to match Unity MonkeVoteOption layout
    vote_options_json = Column(Text, nullable=False, default='["Yes", "No"]')

    # Aggregate counts — incremented on each vote/prediction
    vote_count = Column(Integer, nullable=False, default=0)
    prediction_count = Column(Integer, nullable=False, default=0)

    # Tracks votes per option for richer result display
    # Stored as JSON: [count_option_0, count_option_1]
    vote_counts_per_option_json = Column(Text, nullable=False, default="[0, 0]")
    prediction_counts_per_option_json = Column(Text, nullable=False, default="[0, 0]")

    # Lifecycle
    start_time = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    end_time = Column(DateTime(timezone=True), nullable=True)  # None = no expiry
    is_active = Column(Boolean, nullable=False, default=True)

    # Optional: which TitleId this poll belongs to (multi-game support)
    title_id = Column(String(32), nullable=False, default="63FDD", index=True)

    # Relationship — all votes cast on this poll
    votes = relationship("Vote", back_populates="poll", cascade="all, delete-orphan")

    # ------------------------------------------------------------------ helpers

    @property
    def vote_options(self) -> list[str]:
        return json.loads(self.vote_options_json)

    @vote_options.setter
    def vote_options(self, value: list[str]):
        self.vote_options_json = json.dumps(value)

    @property
    def vote_counts_per_option(self) -> list[int]:
        return json.loads(self.vote_counts_per_option_json)

    @vote_counts_per_option.setter
    def vote_counts_per_option(self, value: list[int]):
        self.vote_counts_per_option_json = json.dumps(value)

    @property
    def prediction_counts_per_option(self) -> list[int]:
        return json.loads(self.prediction_counts_per_option_json)

    @prediction_counts_per_option.setter
    def prediction_counts_per_option(self, value: list[int]):
        self.prediction_counts_per_option_json = json.dumps(value)

    def check_active(self) -> bool:
        """Re-evaluate active status based on end_time; updates is_active in place."""
        if not self.is_active:
            return False
        if self.end_time and datetime.now(timezone.utc) > self.end_time:
            self.is_active = False
        return self.is_active

    def __repr__(self):
        return f"<Poll id={self.id} question={self.question!r} active={self.is_active}>"


class Vote(Base):
    __tablename__ = "votes"

    id = Column(Integer, primary_key=True, index=True)

    # Composite uniqueness: one vote per user per poll (enforced at DB level too)
    playfab_id = Column(String(128), nullable=False, index=True)
    poll_id = Column(Integer, ForeignKey("polls.id"), nullable=False, index=True)

    # Which option the user selected (0 or 1)
    option_index = Column(Integer, nullable=False)

    # True if this was a "prediction" vote, False if a regular vote
    is_prediction = Column(Boolean, nullable=False, default=False)

    # Optional identifiers for analytics / anti-cheat
    oculus_id = Column(String(128), nullable=True)
    user_platform = Column(String(64), nullable=True)
    user_nonce = Column(String(256), nullable=True)

    voted_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    # Relationship back to poll
    poll = relationship("Poll", back_populates="votes")

    __table_args__ = (
        # One entry per (player, poll) — enforced at DB level
        UniqueConstraint("playfab_id", "poll_id", name="uq_vote_player_poll"),
    )

    def __repr__(self):
        return (
            f"<Vote player={self.playfab_id!r} poll={self.poll_id} "
            f"option={self.option_index} prediction={self.is_prediction}>"
        )
