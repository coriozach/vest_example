import csv
import json
import io
from datetime import datetime
import yaml

from .models import Position, BankPosition


def detect_format(stream):
    """Inspect the start of the uploaded file to guess the format.

    Returns one of: 'trades_c', 'trades_pipe', 'positions_yaml'.
    """
    try:
        pos = stream.tell()
    except Exception:
        pos = None
    head = stream.read(4096)
    if isinstance(head, bytes):
        text = head.decode('utf-8', errors='ignore')
    else:
        text = head or ''
    try:
        if pos is not None:
            stream.seek(pos)
        else:
            stream.seek(0)
    except Exception:
        pass

    first = ''
    for line in text.splitlines():
        if line.strip():
            first = line.strip()
            break
    low = first.lower()
    if '|' in first:
        return 'trades_pipe'
    if low.startswith('report_date') or 'positions:' in low or first.startswith('- '):
        return 'positions_yaml'
    if ',' in first:
        if 'tradedate' in low or 'accountid' in low or 'ticker' in low:
            return 'trades_c'
    raise ValueError('unable to detect file format')


def parse_date(s):
    if not s:
        return None
    if isinstance(s, (datetime,)):
        return s.date()
    s = str(s)
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s.split('T')[0], fmt).date()
        except Exception:
            continue
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except Exception as e:
        raise ValueError(f"unable to parse date '{s}': {e}")


def parse_trades_c(stream):
    reader = csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8'))
    rows = []
    for r in reader:
        qty = float(r.get('Quantity', 0))
        side = r.get('TradeType', 'BUY').upper()
        if side == 'SELL':
            qty = -abs(qty)
        rows.append({
            'account': r.get('AccountID'),
            'symbol': r.get('Ticker'),
            'quantity': qty,
            'price': float(r.get('Price', 0)),
            'trade_date': parse_date(r.get('TradeDate'))
        })
    return rows


def parse_trades_pipe(stream):
    reader = csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8'), delimiter='|')
    rows = []
    for r in reader:
        shares = float(r.get('SHARES', 0))
        mv = float(r.get('MARKET_VALUE', 0))
        price = mv / shares if shares != 0 else 0.0
        rows.append({
            'account': r.get('ACCOUNT_ID'),
            'symbol': r.get('SECURITY_TICKER'),
            'quantity': shares,
            'price': price,
            'trade_date': parse_date(r.get('REPORT_DATE'))
        })
    return rows


def parse_positions_yaml(stream):
    data = yaml.safe_load(io.TextIOWrapper(stream, encoding='utf-8'))
    report_date = data.get('report_date')
    rows = []
    for p in data.get('positions', []):
        shares = float(p.get('shares', 0))
        mv = float(p.get('market_value', 0))
        price = mv / shares if shares != 0 else None
        rows.append({
            'account': p.get('account_id'),
            'symbol': p.get('ticker'),
            'quantity': shares,
            'market_price': price,
            'report_date': parse_date(report_date)
        })
    return rows


def ingest_file(stream, fmt, session):
    report = {'rows': 0, 'errors': []}
    if fmt == 'trades_c':
        parsed = parse_trades_c(stream)
    elif fmt == 'trades_pipe':
        parsed = parse_trades_pipe(stream)
    elif fmt in ('positions_yaml', 'positions_bank_yaml', 'positions_bank'):
        parsed = parse_positions_yaml(stream)
    else:
        raise ValueError('unsupported format; supported: trades_c, trades_pipe, positions_yaml')

    for r in parsed:
        if fmt.startswith('trades') or fmt == 'trades_pipe':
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
