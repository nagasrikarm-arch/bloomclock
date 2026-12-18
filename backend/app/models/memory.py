from pydantic import BaseModel, Field


class MemoryReflectRequest(BaseModel):
    query: str = Field(min_length=3, max_length=1000)
    context: str = Field(default="", max_length=2000)
