from __future__ import annotations

import logging
import os
import socket
import sys
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

STU_ID = os.getenv("STU_ID", "230228")
STU_VARIANT = os.getenv("STU_VARIANT", "10")
PORT = int(os.getenv("PORT", "8090"))
ALERT_THRESHOLD_C = float(os.getenv("ALERT_THRESHOLD_C", "60"))
APP_VERSION = "1.0.0"
POD_NAME = socket.gethostname()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger("rules")


class EvaluateIn(BaseModel):
    device_id: str = Field(..., min_length=1, max_length=64)
    temperature: float = Field(..., ge=-100, le=200)


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info(
        "service starting stu_id=%s stu_variant=%s version=%s port=%s alert_threshold_c=%s pod=%s",
        STU_ID,
        STU_VARIANT,
        APP_VERSION,
        PORT,
        ALERT_THRESHOLD_C,
        POD_NAME,
    )
    yield
    log.info(
        "service stopping stu_id=%s stu_variant=%s version=%s pod=%s",
        STU_ID,
        STU_VARIANT,
        APP_VERSION,
        POD_NAME,
    )


app = FastAPI(
    title="SmartHome Rules API",
    description="RSiOT lab 07, variant 10: SmartHome rules service delivered via GitOps.",
    version=APP_VERSION,
    lifespan=lifespan,
)


@app.middleware("http")
async def access_log(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    log.info(
        "request method=%s path=%s status=%s duration_ms=%s pod=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        POD_NAME,
    )
    return response


@app.get("/")
async def root():
    return {
        "service": "rules",
        "version": APP_VERSION,
        "pod": POD_NAME,
        "stu_id": STU_ID,
        "stu_variant": STU_VARIANT,
        "alert_threshold_c": ALERT_THRESHOLD_C,
        "endpoints": ["/health/live", "/health/ready", "/rules", "/rules/evaluate"],
    }


@app.get("/health/live")
async def health_live():
    return {"status": "alive", "pod": POD_NAME, "version": APP_VERSION}


@app.get("/health/ready")
async def health_ready():
    return {"status": "ready", "pod": POD_NAME, "version": APP_VERSION}


@app.get("/rules")
async def list_rules():
    return {
        "rules": [
            {
                "name": "high-temperature",
                "field": "temperature",
                "operator": ">",
                "threshold_c": ALERT_THRESHOLD_C,
            }
        ],
        "count": 1,
    }


@app.post("/rules/evaluate")
async def evaluate(payload: EvaluateIn):
    alert = payload.temperature > ALERT_THRESHOLD_C
    if alert:
        message = (
            f"Temperature {payload.temperature} exceeds threshold "
            f"{ALERT_THRESHOLD_C} for device {payload.device_id}"
        )
    else:
        message = (
            f"Temperature {payload.temperature} is within threshold "
            f"{ALERT_THRESHOLD_C} for device {payload.device_id}"
        )
    log.info(
        "rule evaluated device_id=%s temperature=%s threshold_c=%s alert=%s pod=%s",
        payload.device_id,
        payload.temperature,
        ALERT_THRESHOLD_C,
        alert,
        POD_NAME,
    )
    return {
        "device_id": payload.device_id,
        "temperature": payload.temperature,
        "threshold_c": ALERT_THRESHOLD_C,
        "rule": "high-temperature",
        "alert": alert,
        "message": message,
        "version": APP_VERSION,
        "pod": POD_NAME,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT, log_config=None, access_log=False)
