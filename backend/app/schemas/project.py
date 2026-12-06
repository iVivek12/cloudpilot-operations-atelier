from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = None
    environment: str = Field(default="development", pattern="^(development|staging|production)$")
class ProjectRead(BaseModel):
    id: int
    name: str
    description: str | None
    environment: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
