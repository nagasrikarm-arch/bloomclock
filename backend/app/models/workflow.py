from datetime import date
from pydantic import AliasChoices, BaseModel, Field, field_validator


class BatchCreate(BaseModel):
    flower: str = Field(min_length=2, max_length=80, validation_alias=AliasChoices("flower_name", "flower"))
    cultivar: str = Field(default="", max_length=100)
    received_date: date = Field(validation_alias=AliasChoices("arrival_date", "received_date"))
    quantity: int = Field(gt=0, le=100000)
    current_stage: str = Field(min_length=2, max_length=40, validation_alias=AliasChoices("initial_bloom_stage", "current_stage"))
    notes: str = Field(default="", max_length=1000, validation_alias=AliasChoices("handling_notes", "notes"))
    supplier: str = Field(default="", max_length=120)
    is_synthetic: bool = False

    @field_validator("flower", "current_stage")
    @classmethod
    def require_batch_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return value

    @field_validator("cultivar", "supplier")
    @classmethod
    def strip_optional_batch_text(cls, value: str) -> str:
        return value.strip()


class BatchUpdate(BaseModel):
    flower: str = Field(min_length=2, max_length=80, validation_alias=AliasChoices("flower_name", "flower"))
    cultivar: str = Field(default="", max_length=100)
    received_date: date = Field(validation_alias=AliasChoices("arrival_date", "received_date"))
    quantity: int = Field(gt=0, le=100000)
    initial_bloom_stage: str = Field(
        min_length=2,
        max_length=40,
        validation_alias=AliasChoices("initial_bloom_stage", "current_stage"),
    )
    notes: str = Field(default="", max_length=1000, validation_alias=AliasChoices("handling_notes", "notes"))
    supplier: str = Field(default="", max_length=120)

    @field_validator("flower", "initial_bloom_stage")
    @classmethod
    def require_batch_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return value

    @field_validator("cultivar", "supplier")
    @classmethod
    def strip_optional_batch_text(cls, value: str) -> str:
        return value.strip()


class ObservationCreate(BaseModel):
    observed_on: date
    bloom_stage: str = Field(min_length=2, max_length=40)
    notes: str = Field(default="", max_length=1000)


class EventCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120, validation_alias=AliasChoices("event_name", "name"))
    flower_name: str = Field(default="", max_length=80)
    event_date: date
    desired_stage: str = Field(min_length=2, max_length=40, validation_alias=AliasChoices("desired_bloom_stage", "desired_stage"))
    stem_count: int = Field(gt=0, le=100000, validation_alias=AliasChoices("required_quantity", "stem_count"))

    @field_validator("name", "desired_stage")
    @classmethod
    def require_event_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return value

    @field_validator("flower_name")
    @classmethod
    def strip_event_flower(cls, value: str) -> str:
        return value.strip()


class OutcomeCreate(BaseModel):
    batch_id: int | None = None
    recorded_on: date
    actual_stage: str = Field(min_length=2, max_length=40)
    stems_used: int = Field(ge=0, le=100000)
    notes: str = Field(default="", max_length=2000)
