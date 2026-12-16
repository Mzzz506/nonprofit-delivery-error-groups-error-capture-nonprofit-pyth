import traceback
import uuid

from .infrai_client import InfraiClient
from .models import CampaignReport, DonorReceipt, RunTaskResult, VolunteerReminder, WorkerTask


def deliver(task: WorkerTask) -> RunTaskResult:
    """Make the example's visible business decision for one validated task."""
    if isinstance(task, DonorReceipt):
        if not task.email.strip():
            raise ValueError("donor receipt needs an email destination")
        return RunTaskResult(outcome="sent", reference=task.donation_id)
    if isinstance(task, VolunteerReminder):
        if not task.destination.strip():
            raise ValueError("volunteer reminder needs a destination")
        return RunTaskResult(outcome="queued", reference=task.shift_id)
    if isinstance(task, CampaignReport):
        if not task.recipient_email.strip():
            raise ValueError("campaign report needs a recipient")
        return RunTaskResult(outcome="queued", reference=task.campaign_id)
    raise TypeError("unknown worker task")


def run_and_capture(task: WorkerTask, infrai: InfraiClient) -> RunTaskResult:
    try:
        return deliver(task)
    except Exception as exc:
        task_kind = task.kind
        event_id = str(uuid.uuid4())
        infrai.capture_exception(
            {
                "title": f"{task_kind} delivery failed",
                "message": str(exc),
                "level": "error",
                "fingerprint": ["nonprofit-delivery", task_kind],
                "exception": {
                    "type": type(exc).__name__,
                    "value": str(exc),
                    "stacktrace": traceback.format_exc(),
                },
                "context": {"task": task.model_dump(mode="json"), "event_id": event_id},
            },
            event_id,
        )
        raise

