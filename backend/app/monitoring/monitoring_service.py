
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models.device import Device
from app.db.models.incident import Incident
from app.db.models.monitoring_result import MonitoringResult
from app.monitoring.ping_service import check_device


def monitor_all_devices(db: Session):
    devices = db.query(Device).order_by(Device.id).all()
    results = []

    try:
        for device in devices:
            result = check_device(device.ip_address)

            if result["status"] == "Unknown":
                results.append({
                    "device_id": device.id,
                    "name": device.name,
                    **result,
                })
                continue

            device.status = result["status"]

            db.add(MonitoringResult(
                device_id=device.id,
                status=result["status"],
                latency=result["latency"],
                packet_loss=result["packet_loss"],
            ))

            active_incident = (
                db.query(Incident)
                .filter(
                    Incident.device_id == device.id,
                    Incident.status != "Resolved",
                )
                .first()
            )

            if result["status"] == "Offline":
                if not active_incident:
                    db.add(Incident(
                        device_id=device.id,
                        severity="Critical",
                        status="Open",
                    ))

            elif result["status"] == "Online" and active_incident:
                active_incident.status = "Resolved"
                active_incident.resolved_at = datetime.now(timezone.utc)

            results.append({
                "device_id": device.id,
                "name": device.name,
                **result,
            })

        db.commit()
        return results

    except Exception:
        db.rollback()
        raise
