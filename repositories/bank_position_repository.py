class BankPositionRepository:
    def __init__(self, session_factory, BankPositionModel):
        self._session_factory = session_factory
        self._BankPosition = BankPositionModel

    def get_positions_by_date(self, report_date):
        """Return list of BankPosition objects (or namedtuples) for a report_date."""
        session = self._session_factory()
        try:
            rows = session.query(self._BankPosition.account, self._BankPosition.symbol, self._BankPosition.quantity).filter(self._BankPosition.report_date == report_date).all()
            return rows
        finally:
            session.close()
