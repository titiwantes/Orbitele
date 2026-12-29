from sqlalchemy.orm import Session


class UrlRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
