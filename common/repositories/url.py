from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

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
