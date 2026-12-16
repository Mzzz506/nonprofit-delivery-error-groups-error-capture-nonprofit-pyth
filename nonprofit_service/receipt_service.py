from fastapi import FastAPI, HTTPException

from .delivery_worker import run_and_capture
from .infrai_client import InfraiClient, InfraiError
from .models import DrainRequest, RunTaskRequest, RunTaskResult


service = FastAPI(title="Nonprofit delivery error capture")


def client() -> InfraiClient:
    return InfraiClient()


@service.post("/tasks/run", response_model=RunTaskResult)
def run_task(request: RunTaskRequest) -> RunTaskResult:
    try:
        return run_and_capture(request.task, client())
    except InfraiError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=status, detail=exc.detail) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@service.post("/worker/drain")
def drain_worker(request: DrainRequest) -> dict:
    try:
        return client().consume(request.queue, request.max_messages, request.visibility_timeout)
    except InfraiError as exc:
        status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(status_code=status, detail=exc.detail) from exc

