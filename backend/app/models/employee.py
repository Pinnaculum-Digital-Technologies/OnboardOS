from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field


Role = Literal["software_engineer", "designer", "sales", "manager"]
ToolId = Literal["gsuite", "slack", "github"]


class EmployeeCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    full_name: str = Field(min_length=2)
    email: EmailStr
    role: Role
    department: str = Field(min_length=2)
    start_date: str
    manager_name: str = Field(min_length=2)
    phone_number: str | None = None
    tools_requested: list[ToolId] = Field(default_factory=list)
    service_template_ids: list[str] = Field(default_factory=list, exclude=True)
    connected_service_ids: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("connected_service_ids", "service_connection_ids"),
    )
