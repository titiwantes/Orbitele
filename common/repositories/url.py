from urllib.parse import urlsplit

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session
from w3lib.url import canonicalize_url

from common.models import Crawl, Url


class UrlRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def claim_batch(self, size: int) -> list[Url]:
        ids = self.session.scalars(
            select(Url.id)
            .join(Url.crawl)
            .where(Url.status == "pending", Crawl.status == "running")
            .order_by(Url.id)
            .limit(size)
            .with_for_update(of=Url, skip_locked=True)
        ).all()
        if not ids:
            return []
        urls = self.session.scalars(
            update(Url)
            .where(Url.id.in_(ids))
            .values(
                status="in_progress",
                attempts=Url.attempts + 1,
                locked_at=func.now(),
            )
            .returning(Url),
            execution_options={"synchronize_session": False},
        )
        return sorted(urls, key=lambda url: url.id)

    def add_many(self, crawl_id: int, urls: list[str], depth: int) -> None:
        urls = list(dict.fromkeys(canonicalize_url(url) for url in urls))

        max_pages = self.session.scalar(
            select(Crawl.max_pages)
            .where(Crawl.id == crawl_id)
            .with_for_update(key_share=True)
        )
        known = set(
            self.session.scalars(
                select(Url.url).where(Url.crawl_id == crawl_id, Url.url.in_(urls))
            )
        )
        new = [url for url in urls if url not in known]
        if max_pages is not None:
            count = self.session.scalar(
                select(func.count()).where(Url.crawl_id == crawl_id)
            )
            new = new[: max(max_pages - count, 0)]
        self.session.add_all(
            Url(crawl_id=crawl_id, url=url, domain=urlsplit(url).hostname, depth=depth)
            for url in new
        )

    def finish(self, url_id: int, status: str) -> None:
        self.session.execute(
            update(Url)
            .where(Url.id == url_id)
            .values(status=status, locked_at=None, last_visit=func.now())
        )
