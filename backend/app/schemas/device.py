from pydantic import BaseModel, ConfigDict, Field


class DeviceBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    ip_address: str = Field(..., min_length=7, max_length=45)
    device_type: str = Field(..., max_length=50)
    location: str = Field(..., max_length=100)


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    ip_address: str | None = Field(None, min_length=7, max_length=45)
    device_type: str | None = Field(None, max_length=50)
    location: str | None = Field(None, max_length=100)
    status: str | None = None


class DeviceResponse(DeviceBase):
    id: int
    status: str

    model_config = ConfigDict(from_attributes=True)