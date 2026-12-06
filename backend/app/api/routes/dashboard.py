
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, case, and_
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.device import Device
from app.db.models.incident import Incident
from app.db.models.monitoring_result import MonitoringResult


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def calculate_availability(online_checks: int, total_checks: int) -> float:
    if total_checks <= 0:
        return 0.0

    return round((online_checks / total_checks) * 100, 2)


@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(hours=24)

    total_devices = db.query(Device).count()

    online_devices = db.query(Device).filter(
        Device.status == "Online"
    ).count()

    offline_devices = db.query(Device).filter(
        Device.status == "Offline"
    ).count()

    unknown_devices = db.query(Device).filter(
        Device.status == "Unknown"
    ).count()

    active_incidents = db.query(Incident).filter(
        Incident.status != "Resolved"
    ).count()

    total_checks = db.query(MonitoringResult).filter(
        MonitoringResult.checked_at >= since
    ).count()

    online_checks = db.query(MonitoringResult).filter(
        MonitoringResult.checked_at >= since,
        MonitoringResult.status == "Online",
    ).count()

    average_latency = db.query(
        func.avg(MonitoringResult.latency)
    ).filter(
        MonitoringResult.checked_at >= since,
        MonitoringResult.status == "Online",
    ).scalar()

    availability = calculate_availability(
        online_checks,
        total_checks,
    )

    return {
        "total_devices": total_devices,
        "online_devices": online_devices,
        "offline_devices": offline_devices,
        "unknown_devices": unknown_devices,
        "active_incidents": active_incidents,
        "average_latency": (
            round(float(average_latency), 2)
            if average_latency is not None else 0
        ),
        "availability": availability,
        "total_checks": total_checks,
        "period": "Last 24 hours",
    }


@router.get("/analytics")
def get_dashboard_analytics(
    period: str = Query(default="24h", pattern="^(24h|7d)$"),
    db: Session = Depends(get_db),
):
    if period == "7d":
        since = datetime.now(timezone.utc) - timedelta(days=7)
        period_label = "Last 7 days"
    else:
        since = datetime.now(timezone.utc) - timedelta(hours=24)
        period_label = "Last 24 hours"

    hourly_data = (
        db.query(
            func.date_trunc("hour", MonitoringResult.checked_at).label("time"),
            func.avg(MonitoringResult.latency).label("average_latency"),
            func.avg(MonitoringResult.packet_loss).label("average_packet_loss"),
            func.count(MonitoringResult.id).label("total_checks"),
        )
        .filter(MonitoringResult.checked_at >= since)
        .group_by("time")
        .order_by("time")
        .all()
    )

    latency_trend = [
        {
            "time": row.time.isoformat(),
            "average_latency": (
                round(float(row.average_latency), 2)
                if row.average_latency is not None else 0
            ),
            "total_checks": row.total_checks,
        }
        for row in hourly_data
    ]

    packet_loss_trend = [
        {
            "time": row.time.isoformat(),
            "average_packet_loss": (
                round(float(row.average_packet_loss), 2)
                if row.average_packet_loss is not None else 0
            ),
        }
        for row in hourly_data
    ]

    device_data = (
        db.query(
            Device.id,
            Device.name,
            Device.ip_address,
            Device.status,
            func.count(MonitoringResult.id).label("total_checks"),
            func.sum(
                case((MonitoringResult.status == "Online", 1), else_=0)
            ).label("online_checks"),
        )
        .outerjoin(
            MonitoringResult,
            and_(
                MonitoringResult.device_id == Device.id,
                MonitoringResult.checked_at >= since,
            ),
        )
        .group_by(
            Device.id,
            Device.name,
            Device.ip_address,
            Device.status,
        )
        .order_by(Device.id)
        .all()
    )

    device_availability = []

    for device in device_data:
        total = device.total_checks or 0
        online = device.online_checks or 0

        device_availability.append({
            "device_id": device.id,
            "name": device.name,
            "ip_address": device.ip_address,
            "status": device.status,
            "total_checks": total,
            "online_checks": online,
            "availability": calculate_availability(online, total),
        })

    performance = (
        db.query(
            func.count(MonitoringResult.id).label("total_checks"),
            func.avg(MonitoringResult.latency).label("average_latency"),
            func.max(MonitoringResult.latency).label("max_latency"),
            func.min(MonitoringResult.latency).label("min_latency"),
            func.avg(MonitoringResult.packet_loss).label("average_packet_loss"),
        )
        .filter(
            MonitoringResult.checked_at >= since,
            MonitoringResult.status == "Online",
        )
        .first()
    )

    return {
        "period": period_label,
        "latency_trend": latency_trend,
        "packet_loss_trend": packet_loss_trend,
        "device_availability": device_availability,
        "performance": {
            "total_checks": performance.total_checks or 0,
            "average_latency": (
                round(float(performance.average_latency), 2)
                if performance.average_latency is not None else 0
            ),
            "max_latency": (
                round(float(performance.max_latency), 2)
                if performance.max_latency is not None else 0
            ),
            "min_latency": (
                round(float(performance.min_latency), 2)
                if performance.min_latency is not None else 0
            ),
            "average_packet_loss": (
                round(float(performance.average_packet_loss), 2)
                if performance.average_packet_loss is not None else 0
            ),
        },
    }


@router.get("/device-availability")
def get_device_availability(
    period: str = Query(default="24h", pattern="^(24h|7d)$"),
    db: Session = Depends(get_db),
):
    if period == "7d":
        since = datetime.now(timezone.utc) - timedelta(days=7)
        period_label = "Last 7 days"
    else:
        since = datetime.now(timezone.utc) - timedelta(hours=24)
        period_label = "Last 24 hours"

    device_data = (
        db.query(
            Device.id,
            Device.name,
            Device.ip_address,
            Device.status,
            func.count(MonitoringResult.id).label("total_checks"),
            func.sum(
                case((MonitoringResult.status == "Online", 1), else_=0)
            ).label("online_checks"),
            func.sum(
                case((MonitoringResult.status == "Offline", 1), else_=0)
            ).label("offline_checks"),
        )
        .outerjoin(
            MonitoringResult,
            and_(
                MonitoringResult.device_id == Device.id,
                MonitoringResult.checked_at >= since,
            ),
        )
        .group_by(
            Device.id,
            Device.name,
            Device.ip_address,
            Device.status,
        )
        .order_by(Device.id)
        .all()
    )

    devices = []

    for device in device_data:
        total = device.total_checks or 0
        online = device.online_checks or 0
        offline = device.offline_checks or 0

        devices.append({
            "device_id": device.id,
            "name": device.name,
            "ip_address": device.ip_address,
            "status": device.status,
            "total_checks": total,
            "online_checks": online,
            "offline_checks": offline,
            "availability": calculate_availability(online, total),
        })

    return {
        "period": period_label,
        "total_devices": len(devices),
        "devices": devices,
    }
