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
    retired: bool = False
    proposedFix: str | None = None
    testedFix: str | None = None
    parentRun: str | None = None
    provider: str | None = None
    model: str | None = None
    conversation: str | None = None
    retrieval: dict[str, str | None] | None = None
    matchedMemory: str | None = None
    remoteTrace: str | None = None
    messageId: str | None = None
    elapsedMs: float | None = Field(
        default=None, ge=0, allow_inf_nan=False, strict=True
    )
    us: float | None = None
    usage: int | None = Field(default=None, ge=0, strict=True)
    modelCalls: int | None = Field(default=None, ge=0, strict=True)
    prompt_tokens: int | None = Field(default=None, ge=0, strict=True)
    completion_tokens: int | None = Field(default=None, ge=0, strict=True)
    usageTracked: bool | None = None


class Trial(BaseModel):
    ticket: int
    at: int
    originRun: str
    fresh: Run
    shared: Run


class FailedComparison(BaseModel):
    ticket: int
    at: int
    originRun: str
    requestId: str


class LiveExport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    mode: Literal["live"]
    trials: list[Trial] = Field(min_length=1)
    failedComparisons: list[FailedComparison] = Field(default_factory=list)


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
    failedComparisons: list[FailedComparison] = Field(default_factory=list)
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


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    raw: str = Field(min_length=1, max_length=1024)
    sixDigitIds: bool = False


class SampleCandidate(BaseModel):
    code: str
    fix: str
    output: str


class SampleCheck(BaseModel):
    checked: int
    matches: int
    candidate: SampleCandidate | None
