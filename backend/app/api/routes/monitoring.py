
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.device import Device
from app.db.models.monitoring_result import MonitoringResult


router = APIRouter(
    prefix="/devices",
    tags=["Monitoring"],
)


@router.get("/{device_id}/metrics")
def get_device_metrics(
    device_id: int,
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    device = db.query(Device).filter(
        Device.id == device_id
    ).first()

    if not device:
        raise HTTPException(
            status_code=404,
            detail="Device not found",
        )

    records = (
        db.query(MonitoringResult)
        .filter(MonitoringResult.device_id == device_id)
        .order_by(MonitoringResult.checked_at.desc())
        .limit(limit)
        .all()
    )

    return records
