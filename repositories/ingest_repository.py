import io

from ..models import Position, BankPosition
from ..ingest import parse_trades_c, parse_trades_pipe, parse_positions_yaml


class IngestRepository:
    def __init__(self, session_factory):
        self._session_factory = session_factory

    def ingest_stream(self, stream, fmt):
        """Parse the provided stream according to fmt and persist rows.

        Returns a report dict {rows, errors}.
        """
        # ensure stream is at start for parsers
        try:
            stream.seek(0)
        except Exception:
            pass

        if fmt == 'trades_c':
            parsed = parse_trades_c(stream)
        elif fmt == 'trades_pipe':
            parsed = parse_trades_pipe(stream)
        elif fmt in ('positions_yaml', 'positions_bank_yaml', 'positions_bank'):
            parsed = parse_positions_yaml(stream)
        else:
            raise ValueError('unsupported format; supported: trades_c, trades_pipe, positions_yaml')

        report = {'rows': 0, 'errors': []}
        session = self._session_factory()
        try:
            for r in parsed:
                if fmt.startswith('trades'):
                    if not r['account'] or not r['symbol']:
                        report['errors'].append({'row': r, 'error': 'missing account or symbol'})
                        continue
                    t = Position(account=r['account'], symbol=r['symbol'], quantity=r['quantity'], price=r.get('price', 0.0), trade_date=r.get('trade_date'))
                    session.add(t)
                    report['rows'] += 1
                else:
                    if not r['account'] or not r['symbol']:
                        report['errors'].append({'row': r, 'error': 'missing account or symbol'})
                        continue
                    p = BankPosition(account=r['account'], symbol=r['symbol'], quantity=r['quantity'], market_price=r.get('market_price'), report_date=r.get('report_date'))
                    session.add(p)
                    report['rows'] += 1
            session.commit()
            return report
        finally:
            session.close()
