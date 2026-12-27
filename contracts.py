"""Boundary models for the providers and the HTTP API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Proposal(BaseModel):
    model_config = ConfigDict(strict=True)
    op: int = Field(ge=-1, le=7)


class Verdict(BaseModel):
    model_config = ConfigDict(strict=True)
    test: bool
    reason: str = Field(min_length=1, max_length=1000)


class Ticket(BaseModel):
    id: int
    topic: str
    title: str
    body: str
    raw: str
    version: str
    agent: Literal["Atlas", "Nova", "Lumen"]
    city: str


class Rule(BaseModel):
    code: str
    topic: str
    fix: str
    op: int
    source: int
    version: str
    human: bool = False
    originRun: str | None = None
    approvalId: str | None = None
    remoteId: str | None = None


class Run(BaseModel):
    runId: str
    rule: Rule
    output: str | None
    note: str
    status: Literal["Verified", "Reused", "Escalated"]
    trace: list[tuple[str, str]]
    recalled: bool
    preview: str
    human: bool = False
    ticket: int | None = None
    parentRun: str | None = None
    provider: str | None = None
    model: str | None = None
    conversation: str | None = None
    retrieval: dict[str, str | None] | None = None
    matchedMemory: str | None = None
    remoteTrace: str | None = None
    messageId: str | None = None
    elapsedMs: float | None = None
    us: float | None = None
    usage: int | None = None
    modelCalls: int | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    usageTracked: bool | None = None


class Trial(BaseModel):
    ticket: int
    at: int
    originRun: str
    fresh: Run
    shared: Run


class Event(BaseModel):
    ticket: int
    action: str
    agent: str
    at: int


class Workspace(BaseModel):
    rev: int
    tickets: list[Ticket]
    runs: dict[str, Run]
    decisions: list[Run] = Field(default_factory=list)
    bank: dict[str, Rule]
    trials: list[Trial] = Field(default_factory=list)
    pending: dict[str, str] = Field(default_factory=dict)
    live: bool
    liveAvailable: bool
    history: list[Event]


class Revision(BaseModel):
    rev: int = Field(ge=1)


class Measurement(BaseModel):
    ticket: int
    arm: Literal["Shared", "Isolated"]
    outcome: Literal["Verified", "Reused", "Escalated"]
    steps: int
    microseconds: float
    tokens: int | None
