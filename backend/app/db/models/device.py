
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    name: Mapped[str] = mapped_column(String(100), nullable=False)

    ip_address: Mapped[str] = mapped_column(
        String(45),
        unique=True,
        nullable=False,
        index=True
    )

    device_type: Mapped[str] = mapped_column(String(50), nullable=False)

    location: Mapped[str] = mapped_column(String(100), nullable=False)

    status: Mapped[str] = mapped_column(
        String(20),
        default="Unknown",
        nullable=False
    )
