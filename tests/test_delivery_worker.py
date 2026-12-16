import pytest

from nonprofit_service.delivery_worker import deliver, run_and_capture
from nonprofit_service.models import DonorReceipt, VolunteerReminder


class RecordingInfrai:
    def __init__(self) -> None:
        self.captures: list[tuple[dict, str]] = []

    def capture_exception(self, exception: dict, event_id: str) -> dict:
        self.captures.append((exception, event_id))
        return {"event_id": event_id}


def test_valid_receipt_is_sent_with_donation_reference() -> None:
    receipt = DonorReceipt(
        kind="donor_receipt",
        donor_id="donor_42",
        donation_id="gift_17",
        amount_cents=7500,
        email="donor@example.org",
    )

    result = deliver(receipt)

    assert result.outcome == "sent"
    assert result.reference == "gift_17"


def test_invalid_reminder_is_captured_with_stable_grouping() -> None:
    infrai = RecordingInfrai()
    reminder = VolunteerReminder(
        kind="volunteer_reminder",
        volunteer_id="vol_9",
        shift_id="shift_3",
        destination=" ",
    )

    with pytest.raises(ValueError, match="needs a destination"):
        run_and_capture(reminder, infrai)  # type: ignore[arg-type]

    exception, event_id = infrai.captures[0]
    assert exception["fingerprint"] == ["nonprofit-delivery", "volunteer_reminder"]
    assert exception["context"]["event_id"] == event_id

