from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.device import Device
from app.schemas.incident import (
    IncidentCreate,
    IncidentUpdate,
    IncidentResponse
)
from app.services import incident_service


router = APIRouter(
    prefix="/incidents",
    tags=["Incidents"]
)


@router.get("/", response_model=list[IncidentResponse])
def read_incidents(db: Session = Depends(get_db)):
    return incident_service.get_incidents(db)


@router.get("/{incident_id}", response_model=IncidentResponse)
def read_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = incident_service.get_incident(db, incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return incident


@router.post("/", response_model=IncidentResponse, status_code=201)
def create_incident(
    incident_data: IncidentCreate,
    db: Session = Depends(get_db)
):
    device = db.query(Device).filter(
        Device.id == incident_data.device_id
    ).first()

    if not device:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )

    return incident_service.create_incident(db, incident_data)


@router.patch("/{incident_id}", response_model=IncidentResponse)
def update_incident(
    incident_id: int,
    incident_data: IncidentUpdate,
    db: Session = Depends(get_db)
):
    incident = incident_service.update_incident(
        db, incident_id, incident_data
    )

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return incident


@router.delete("/{incident_id}", status_code=204)
def remove_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    deleted = incident_service.delete_incident(db, incident_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )