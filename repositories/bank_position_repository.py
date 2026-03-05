from sqlalchemy import func


class BankPositionRepository:
    def __init__(self, session_factory, BankPositionModel):
        self._session_factory = session_factory
        self._BankPosition = BankPositionModel

    def get_positions_by_date(self, report_date, latest=True):
        """Return list of BankPosition objects (or namedtuples) for a report_date."""
        session = self._session_factory()
        try:
            if latest:
                # subquery selecting max(report_date) per account/symbol <= date
                subq = (
                    session.query(
                        self._BankPosition.account.label('acct'),
                        self._BankPosition.symbol.label('sym'),
                        func.max(self._BankPosition.report_date).label('maxd'),
                    )
                    .filter(self._BankPosition.report_date <= report_date)
                    .group_by(self._BankPosition.account, self._BankPosition.symbol)
                    .subquery()
                )
                rows = (
                    session.query(self._BankPosition.account, self._BankPosition.symbol, self._BankPosition.quantity)
                    .join(subq, 
                          (self._BankPosition.account == subq.c.acct) &
                          (self._BankPosition.symbol == subq.c.sym) &
                          (self._BankPosition.report_date == subq.c.maxd))
                    .all()
                )
            else:
                rows = session.query(self._BankPosition.account, self._BankPosition.symbol, self._BankPosition.quantity).filter(self._BankPosition.report_date == report_date).all()
            return rows
        finally:
            session.close()
