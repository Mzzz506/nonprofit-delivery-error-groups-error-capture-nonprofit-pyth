from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field


class DonorReceipt(BaseModel):
    kind: Literal["donor_receipt"]
    donor_id: str
    donation_id: str
    amount_cents: int = Field(gt=0)
    email: str


class VolunteerReminder(BaseModel):
    kind: Literal["volunteer_reminder"]
    volunteer_id: str
    shift_id: str
    destination: str


class CampaignReport(BaseModel):
    kind: Literal["campaign_report"]
    campaign_id: str
    recipient_email: str
    donation_count: int = Field(ge=0)


WorkerTask = Annotated[
    Union[DonorReceipt, VolunteerReminder, CampaignReport],
    Field(discriminator="kind"),
]


class RunTaskRequest(BaseModel):
    task: WorkerTask


class RunTaskResult(BaseModel):
    outcome: Literal["sent", "queued"]
    reference: str


class DrainRequest(BaseModel):
    queue: str
    max_messages: int = Field(default=10, ge=1, le=100)
    visibility_timeout: int = Field(default=60, ge=1, le=3600)

