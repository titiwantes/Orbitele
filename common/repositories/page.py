from sqlalchemy.orm import Session

from common.models import Page


class PageRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, url_id: int, http_code: int, html_hash: str | None) -> None:
        self.session.add(Page(url_id=url_id, http_code=http_code, html_hash=html_hash))
