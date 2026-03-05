from sqlalchemy import func


class PositionRepository:
    def __init__(self, session_factory, PositionModel):
        self._session_factory = session_factory
        self._Position = PositionModel

    def aggregate_positions(self, report_date, account=None, cumulative=False):
        """Return aggregated positions for a given trade/report date.

        Returns list of dicts: {'account','symbol','quantity','market_value'}
        """
        session = self._session_factory()
        try:
            q = session.query(
                self._Position.account,
                self._Position.symbol,
                func.sum(self._Position.quantity).label('quantity'),
                func.sum(self._Position.quantity * self._Position.price).label('market_value'),
            )
            if cumulative:
                q = q.filter(self._Position.trade_date <= report_date)
            else:
                q = q.filter(self._Position.trade_date == report_date)
            if account:
                q = q.filter(self._Position.account == account)
            q = q.group_by(self._Position.account, self._Position.symbol)
            rows = q.all()
            out = []
            for acct, sym, qty, mv in rows:
                out.append({'account': acct, 'symbol': sym, 'quantity': qty, 'market_value': mv})
            return out
        finally:
            session.close()

    def aggregate_trade_qty(self, report_date, cumulative=False):
        """Return list of tuples (account, symbol, qty) aggregated by trade_date."""
        session = self._session_factory()
        try:
            q = session.query(
                self._Position.account,
                self._Position.symbol,
                func.sum(self._Position.quantity).label('qty'),
            )
            if cumulative:
                q = q.filter(self._Position.trade_date <= report_date)
            else:
                q = q.filter(self._Position.trade_date == report_date)
            rows = q.group_by(self._Position.account, self._Position.symbol).all()
            return rows
        finally:
            session.close()

    def account_symbol_market_values(self, report_date):
        """Return rows (account, symbol, market_value) for compliance checks."""
        session = self._session_factory()
        try:
            rows = session.query(
                self._Position.account,
                self._Position.symbol,
                func.sum(self._Position.quantity * self._Position.price).label('mv'),
            ).filter(self._Position.trade_date == report_date).group_by(self._Position.account, self._Position.symbol).all()
            return rows
        finally:
            session.close()
