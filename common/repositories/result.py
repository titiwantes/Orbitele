from sqlalchemy.orm import Session


class ResultRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
