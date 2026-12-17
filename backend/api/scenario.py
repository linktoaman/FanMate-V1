"""Define and load the public v1 scenario contract."""

from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

SCENARIO_PATH = Path(__file__).resolve().parents[1] / "fixtures" / (
    "northbank.v1.json"
)
NonEmptyString = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]


class _WireModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class _Identified(_WireModel):
    id: NonEmptyString


class _Event(_Identified):
    home_team: NonEmptyString = Field(alias="homeTeam")
    away_team: NonEmptyString = Field(alias="awayTeam")
    venue: NonEmptyString
    date_label: NonEmptyString = Field(alias="dateLabel")


class _Landmark(_Identified):
    name: NonEmptyString


class _Member(_Identified):
    name: NonEmptyString
    location: NonEmptyString


def _check_unique_ids(records: tuple[_Identified, ...]) -> None:
    if len({record.id for record in records}) != len(records):
        raise ValueError("Collection IDs must be unique")


class _Group(_WireModel):
    members: tuple[_Member, ...] = Field(min_length=1)
    landmarks: tuple[_Landmark, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check_collections(self) -> Self:
        _check_unique_ids(self.members)
        _check_unique_ids(self.landmarks)
        return self


class _Seat(_Identified):
    section: NonEmptyString
    row: NonEmptyString
    seat: NonEmptyString


class _Seats(_WireModel):
    attendee: _Seat
    other: _Seat
    group: _Seat
    swap_candidate_seat_id: NonEmptyString = Field(alias="swapCandidateSeatId")

    @model_validator(mode="after")
    def _check_seats(self) -> Self:
        seats = (self.attendee, self.other, self.group)
        _check_unique_ids(seats)
        if len({(seat.section, seat.row, seat.seat) for seat in seats}) != 3:
            raise ValueError("Seat assignments must be distinct")
        if self.swap_candidate_seat_id != self.other.id:
            raise ValueError("Swap candidate must reference the other seat")
        return self


class _Report(_Identified):
    item: NonEmptyString
    description: NonEmptyString
    last_seen: NonEmptyString = Field(alias="lastSeen")


class _Candidate(_Identified):
    report_id: NonEmptyString = Field(alias="reportId")
    description: NonEmptyString


class _VerificationDetail(_Identified):
    label: NonEmptyString


class _Pickup(_WireModel):
    candidate_id: NonEmptyString = Field(alias="candidateId")
    instructions: NonEmptyString


class _Lost(_WireModel):
    report: _Report
    candidate: _Candidate
    verification_details: tuple[_VerificationDetail, ...] = Field(
        alias="verificationDetails", min_length=2,
    )
    pickup: _Pickup

    @model_validator(mode="after")
    def _check_details_and_references(self) -> Self:
        _check_unique_ids(self.verification_details)
        labels = {
            detail.label.strip().casefold()
            for detail in self.verification_details
        }
        if len(labels) < 2:
            raise ValueError("Verification needs two distinct details")
        if self.candidate.report_id != self.report.id:
            raise ValueError("Lost-item candidate must reference the report")
        if self.pickup.candidate_id != self.candidate.id:
            raise ValueError("Pickup must reference the lost-item candidate")
        return self


class Scenario(_WireModel):
    """Represent the validated, immutable v1 wire payload."""

    contract_version: Literal[1] = Field(alias="contractVersion")
    revision: NonEmptyString
    event: _Event
    group: _Group
    seats: _Seats
    lost: _Lost

    @field_validator("contract_version", mode="before")
    @classmethod
    def _check_version_type(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Contract version must be an integer")
        return value


def load_scenario(path: Path) -> Scenario | None:
    """Return a validated snapshot, or None if the package is unavailable."""
    try:
        return Scenario.model_validate_json(path.read_bytes())
    except (OSError, ValidationError):
        return None
