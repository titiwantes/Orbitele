from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    MetaData,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "pk": "%(table_name)s_pkey",
            "fk": "%(table_name)s_%(column_0_N_name)s_fkey",
            "uq": "%(table_name)s_%(column_0_N_name)s_key",
            "ix": "%(table_name)s_%(column_0_N_name)s_idx",
        }
    )
    type_annotation_map = {
        str: Text,
        datetime: DateTime(timezone=True),
        dict[str, Any]: JSONB,
    }


class Crawl(Base):
    __tablename__ = "crawls"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    name: Mapped[str]
    start_url: Mapped[str]
    rules: Mapped[dict[str, Any]]
    max_depth: Mapped[int]
    max_pages: Mapped[int | None]
    status: Mapped[str] = mapped_column(server_default="draft")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    urls: Mapped[list["Url"]] = relationship(back_populates="crawl")
    filters: Mapped[list["Filter"]] = relationship(back_populates="crawl")


class Url(Base):
    __tablename__ = "urls"
    __table_args__ = (
        UniqueConstraint("crawl_id", "url"),
        Index("urls_pending_idx", "id", postgresql_where=text("status = 'pending'")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    crawl_id: Mapped[int] = mapped_column(ForeignKey("crawls.id"))
    url: Mapped[str]
    domain: Mapped[str]
    depth: Mapped[int] = mapped_column(server_default="0")
    status: Mapped[str] = mapped_column(server_default="pending")
    attempts: Mapped[int] = mapped_column(server_default="0")
    locked_at: Mapped[datetime | None]
    last_visit: Mapped[datetime | None]

    crawl: Mapped["Crawl"] = relationship(back_populates="urls")
    pages: Mapped[list["Page"]] = relationship(back_populates="url")


class Page(Base):
    __tablename__ = "pages"
    __table_args__ = (
        Index("pages_pending_idx", "id", postgresql_where=text("status = 'pending'")),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    url_id: Mapped[int] = mapped_column(ForeignKey("urls.id"), index=True)

    html_hash: Mapped[str | None]
    http_code: Mapped[int]
    fetched_at: Mapped[datetime] = mapped_column(server_default=func.now())
    status: Mapped[str] = mapped_column(server_default="pending")
    attempts: Mapped[int] = mapped_column(server_default="0")
    locked_at: Mapped[datetime | None]

    url: Mapped["Url"] = relationship(back_populates="pages")
    results: Mapped[list["Result"]] = relationship(back_populates="page")


class Filter(Base):
    __tablename__ = "filters"
    __table_args__ = (
        UniqueConstraint("crawl_id", "name", "version"),
        # Only one active version per filter.
        Index(
            "filters_active_crawl_id_name_key",
            "crawl_id",
            "name",
            unique=True,
            postgresql_where=text("active"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    crawl_id: Mapped[int] = mapped_column(ForeignKey("crawls.id"))
    name: Mapped[str]
    version: Mapped[int] = mapped_column(server_default="1")
    active: Mapped[bool] = mapped_column(server_default=false())
    config: Mapped[dict[str, Any]]

    crawl: Mapped["Crawl"] = relationship(back_populates="filters")
    results: Mapped[list["Result"]] = relationship(back_populates="filter")


class Result(Base):
    __tablename__ = "results"

    __table_args__ = (UniqueConstraint("page_id", "filter_id", "item_index"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id"))
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    item_index: Mapped[int] = mapped_column(server_default="0")
    data: Mapped[dict[str, Any]]
    extracted_at: Mapped[datetime] = mapped_column(server_default=func.now())

    page: Mapped["Page"] = relationship(back_populates="results")
    filter: Mapped["Filter"] = relationship(back_populates="results")
