
from unittest.mock import patch, MagicMock

from app.db.database import SessionLocal
from app.db.models.device import Device
from app.db.models.incident import Incident
from app.monitoring.monitoring_service import monitor_all_devices
from app.db.models.monitoring_result import MonitoringResult
from app.api.routes.dashboard import calculate_availability


def test_incident_auto_resolve():
    db = SessionLocal()

    device = None

    try:
        device = Device(
            name="Monitoring Test Device",
            ip_address="192.0.2.10",
            device_type="Test",
            location="Testing Lab",
            status="Online",
        )
        db.add(device)
        db.commit()
        db.refresh(device)

        mock_query = MagicMock()
        mock_query.order_by.return_value.all.return_value = [device]

        with (
            patch.object(db, "query", side_effect=[
                mock_query,
                db.query(Incident),
                db.query(Incident),
            ]),
            patch(
                "app.monitoring.monitoring_service.check_device",
                return_value={
                    "ip_address": device.ip_address,
                    "status": "Offline",
                    "latency": None,
                    "packet_loss": 1.0,
                },
            ),
        ):
            monitor_all_devices(db)

        incident = (
            db.query(Incident)
            .filter(Incident.device_id == device.id)
            .first()
        )

        assert incident is not None
        assert incident.status == "Open"

        mock_query = MagicMock()
        mock_query.order_by.return_value.all.return_value = [device]

        with (
            patch.object(db, "query", side_effect=[
                mock_query,
                db.query(Incident),
                db.query(Incident),
            ]),
            patch(
                "app.monitoring.monitoring_service.check_device",
                return_value={
                    "ip_address": device.ip_address,
                    "status": "Online",
                    "latency": 5.0,
                    "packet_loss": 0.0,
                },
            ),
        ):
            monitor_all_devices(db)

        db.refresh(incident)

        assert incident.status == "Resolved"
        assert incident.resolved_at is not None

    finally:
        if device is not None:
            db.delete(device)
            db.commit()
        db.close()



def test_no_duplicate_incidents():
    db = SessionLocal()
    device = None

    try:
        device = Device(
            name="Duplicate Test Device",
            ip_address="192.0.2.11",
            device_type="Test",
            location="Testing Lab",
            status="Online",
        )
        db.add(device)
        db.commit()
        db.refresh(device)

        original_query = db.query

        mock_query = MagicMock()
        mock_query.order_by.return_value.all.return_value = [device]

        with (
            patch.object(
                db,
                "query",
                side_effect=lambda model: (
                    mock_query if model == Device else original_query(model)
                ),
            ),
            patch(
                "app.monitoring.monitoring_service.check_device",
                return_value={
                    "ip_address": device.ip_address,
                    "status": "Offline",
                    "latency": None,
                    "packet_loss": 1.0,
                },
            ),
        ):
            for _ in range(3):
                monitor_all_devices(db)

        incidents = (
            db.query(Incident)
            .filter(Incident.device_id == device.id)
            .all()
        )

        assert len(incidents) == 1
        assert incidents[0].status == "Open"

    finally:
        if device is not None:
            db.delete(device)
            db.commit()
        db.close()


def test_monitoring_history_saved():
    db = SessionLocal()
    device = None

    try:
        device = Device(
            name="History Test Device",
            ip_address="192.0.2.12",
            device_type="Test",
            location="Testing Lab",
            status="Online",
        )
        db.add(device)
        db.commit()
        db.refresh(device)

        original_query = db.query
        mock_query = MagicMock()
        mock_query.order_by.return_value.all.return_value = [device]

        with (
            patch.object(
                db,
                "query",
                side_effect=lambda model: (
                    mock_query if model == Device else original_query(model)
                ),
            ),
            patch(
                "app.monitoring.monitoring_service.check_device",
                return_value={
                    "ip_address": device.ip_address,
                    "status": "Online",
                    "latency": 12.5,
                    "packet_loss": 0.0,
                },
            ),
        ):
            monitor_all_devices(db)

        history = (
            original_query(MonitoringResult)
            .filter(MonitoringResult.device_id == device.id)
            .all()
        )

        assert len(history) == 1
        assert history[0].status == "Online"
        assert history[0].latency == 12.5
        assert history[0].packet_loss == 0.0
        assert history[0].checked_at is not None

    finally:
        if device is not None:
            db.delete(device)
            db.commit()
        db.close()

def test_calculate_availability():
    assert calculate_availability(95, 100) == 95.0
    assert calculate_availability(50, 100) == 50.0
    assert calculate_availability(0, 100) == 0.0
    assert calculate_availability(0, 0) == 0.0

