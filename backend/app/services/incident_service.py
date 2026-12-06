from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.db.models.incident import Incident
from app.schemas.incident import IncidentCreate, IncidentUpdate


def get_incidents(db: Session):
    return db.query(Incident).order_by(Incident.id.desc()).all()


def get_incident(db: Session, incident_id: int):
    return db.query(Incident).filter(
        Incident.id == incident_id
    ).first()


def create_incident(db: Session, incident_data: IncidentCreate):
    new_incident = Incident(
        device_id=incident_data.device_id,
        severity=incident_data.severity,
        status="Open",
    )

    db.add(new_incident)
    db.commit()
    db.refresh(new_incident)

    return new_incident


def update_incident(
    db: Session,
    incident_id: int,
    incident_data: IncidentUpdate
):
    incident = get_incident(db, incident_id)

    if not incident:
        return None

    update_data = incident_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(incident, key, value)

    if update_data.get("status") == "Resolved":
        incident.resolved_at = datetime.now(timezone.utc)

    elif update_data.get("status") in ["Open", "Acknowledged"]:
        incident.resolved_at = None

    db.commit()
    db.refresh(incident)

    return incident


def delete_incident(db: Session, incident_id: int):
    incident = get_incident(db, incident_id)

    if not incident:
        return False

    db.delete(incident)
    db.commit()

    return True