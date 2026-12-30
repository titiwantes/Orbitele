from sqlalchemy import update
from sqlalchemy.orm import Session

from common.models import Crawl, Url


class CrawlRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def finish_completed(self) -> None:
        self.session.execute(
            update(Crawl)
            .where(
                Crawl.status == "running",
                ~Crawl.urls.any(Url.status.in_(["pending", "in_progress"])),
            )
            .values(status="done"),
            execution_options={"synchronize_session": False},
        )
