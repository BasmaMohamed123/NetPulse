from sqlalchemy.orm import Session

from app.db.models.device import Device
from app.schemas.device import DeviceCreate, DeviceUpdate


def get_devices(db: Session):
    return db.query(Device).order_by(Device.id).all()


def get_device(db: Session, device_id: int):
    return db.query(Device).filter(Device.id == device_id).first()


def create_device(db: Session, device_data: DeviceCreate):
    new_device = Device(
        name=device_data.name,
        ip_address=device_data.ip_address,
        device_type=device_data.device_type,
        location=device_data.location,
        status="Unknown",
    )

    db.add(new_device)
    db.commit()
    db.refresh(new_device)

    return new_device


def update_device(db: Session, device_id: int, device_data: DeviceUpdate):
    device = get_device(db, device_id)

    if not device:
        return None

    update_data = device_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(device, key, value)

    db.commit()
    db.refresh(device)

    return device


def delete_device(db: Session, device_id: int):
    device = get_device(db, device_id)

    if not device:
        return False

    db.delete(device)
    db.commit()

    return True