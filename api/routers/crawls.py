import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from api.schemas.crawl import CrawlCreate, CrawlRead
from common.db import Session
from common.models import Crawl
from common.repositories import UrlRepository

ROOT = Path(__file__).parents[2]

router = APIRouter(prefix="/crawls", tags=["crawls"])
spiders: dict[int, subprocess.Popen] = {}


@router.get("", response_model=list[CrawlRead])
def list_crawls():
    with Session() as session:
        return session.scalars(select(Crawl).order_by(Crawl.id.desc())).all()


@router.post("", status_code=201, response_model=CrawlRead)
def create_crawl(data: CrawlCreate):
    with Session.begin() as session:
        crawl = Crawl(**data.model_dump(mode="json"))
        session.add(crawl)
        session.flush()
        UrlRepository(session).add_many(crawl.id, [crawl.start_url], depth=0)
        session.refresh(crawl)
    return crawl


@router.post("/{crawl_id}/start", status_code=202, response_model=CrawlRead)
def start_crawl(crawl_id: int):
    spider = spiders.get(crawl_id)
    if spider and spider.poll() is None:
        raise HTTPException(409, "Crawl already started")
    with Session.begin() as session:
        crawl = session.get(Crawl, crawl_id)
        if crawl is None:
            raise HTTPException(404, "Crawl not found")
        crawl.status = "running"

    spiders[crawl_id] = subprocess.Popen(
        [sys.executable, "-m", "scrapy", "crawl", "pages"], cwd=ROOT
    )
    return crawl
