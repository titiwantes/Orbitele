from sqlalchemy.orm import Session


class FilterRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
