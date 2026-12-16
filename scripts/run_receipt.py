from nonprofit_service.delivery_worker import deliver
from nonprofit_service.models import DonorReceipt


receipt = DonorReceipt(
    kind="donor_receipt",
    donor_id="donor_42",
    donation_id="gift_2026_0917",
    amount_cents=7500,
    email="donor@example.org",
)

if __name__ == "__main__":
    result = deliver(receipt)
    print(result.model_dump_json())

