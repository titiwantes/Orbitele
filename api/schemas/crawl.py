import re

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Rules(BaseModel):
    model_config = ConfigDict(extra="forbid")

    follow: list[re.Pattern[str]] = []
    exclude: list[re.Pattern[str]] = []
    domains: list[str] = []


class CrawlCreate(BaseModel):
    name: str
    start_url: HttpUrl
    rules: Rules = Rules()
    max_depth: int = Field(ge=0)
    max_pages: int | None = Field(default=None, ge=1)


class CrawlRead(BaseModel):
    id: int
    name: str
    status: str
