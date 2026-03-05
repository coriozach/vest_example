from flask import Blueprint, request, jsonify


def create_reporting_blueprint(deps):
    bp = Blueprint('reporting', __name__)

    @bp.route('/positions')
    def positions():
        account = request.args.get('account')
        date_s = request.args.get('date')
        if not date_s:
            return jsonify({'error': 'date required'}), 400
        report_date = __import__('datetime').datetime.strptime(date_s, '%Y-%m-%d').date()
        cumulative = request.args.get('cumulative', '1') not in ('0', 'false', 'False')
        position_repo = deps['position_repo']
        out = position_repo.aggregate_positions(report_date, account=account, cumulative=cumulative)
        return jsonify({'positions': out})

    @bp.route('/compliance/concentration')
    def compliance():
        date_s = request.args.get('date')
        if not date_s:
            return jsonify({'error': 'date required'}), 400
        report_date = __import__('datetime').datetime.strptime(date_s, '%Y-%m-%d').date()
        position_repo = deps['position_repo']
        rows = position_repo.account_symbol_market_values(report_date)
        acc_totals = {}
        acc_symbols = {}
        for account, symbol, mv in rows:
            acc_totals[account] = acc_totals.get(account, 0) + (mv or 0)
            acc_symbols.setdefault(account, []).append((symbol, mv or 0))
        breaches = []
        for acc, total in acc_totals.items():
            if total <= 0:
                continue
            for sym, mv in acc_symbols[acc]:
                if (mv / total) > 0.2:
                    breaches.append({'account': acc, 'symbol': sym, 'market_value': mv, 'account_total': total, 'pct': mv/total})
        return jsonify({'breaches': breaches})

    @bp.route('/reconciliation')
    def reconciliation():
        date_s = request.args.get('date')
        if not date_s:
            return jsonify({'error': 'date required'}), 400
        report_date = __import__('datetime').datetime.strptime(date_s, '%Y-%m-%d').date()
        position_repo = deps['position_repo']
        bank_repo = deps['bankposition_repo']
        cumulative = request.args.get('cumulative', '1') not in ('0', 'false', 'False')
        trades = position_repo.aggregate_trade_qty(report_date, cumulative=cumulative)
        # for bank positions we always want the latest snapshot <= date
        poses = bank_repo.get_positions_by_date(report_date, latest=True)
        pos_map = {(p.account, p.symbol): p.quantity for p in poses}
        discrepancies = []
        for acct, sym, qty in trades:
            pos_qty = pos_map.get((acct, sym))
            if pos_qty is None:
                discrepancies.append({'account': acct, 'symbol': sym, 'trade_qty': qty, 'position_qty': None, 'reason': 'no position for symbol'})
            elif abs((pos_qty) - qty) > 1e-6:
                discrepancies.append({'account': acct, 'symbol': sym, 'trade_qty': qty, 'position_qty': pos_qty, 'reason': 'qty mismatch'})
        return jsonify({'discrepancies': discrepancies})

    return bp
