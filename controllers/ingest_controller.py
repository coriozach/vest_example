from flask import Blueprint, request, jsonify


def create_ingest_blueprint(deps):
    bp = Blueprint('ingest', __name__)

    @bp.route('/ingest', methods=['POST'])
    def ingest():
        f = request.files.get('file')
        if not f:
            return jsonify({'error': 'file required'}), 400
        try:
            fmt = deps['detect_format'](f.stream)
            ingest_repo = deps.get('ingest_repo')
            if ingest_repo is None:
                return jsonify({'error': 'ingest repository not configured'}), 500
            report = ingest_repo.ingest_stream(f.stream, fmt)
            return jsonify({'status': 'ok', 'detected_format': fmt, 'report': report})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return bp
