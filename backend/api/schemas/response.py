
from pydantic import BaseModel


class RootResponse(BaseModel):
    project: str
    message: str
    status: str


class HealthResponse(BaseModel):
    status: str
    application: str
    version: str
