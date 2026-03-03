from flask import Blueprint

def create_container():
    """Assemble dependencies for controllers."""
    from .db import get_session
    from .ingest import detect_format
    from .models import Position, BankPosition

    # repository classes
    from .repositories.position_repository import PositionRepository
    from .repositories.bank_position_repository import BankPositionRepository

    # instantiate repositories with the session factory and models
    position_repo = PositionRepository(get_session, Position)
    bankposition_repo = BankPositionRepository(get_session, BankPosition)
    from .repositories.ingest_repository import IngestRepository
    ingest_repo = IngestRepository(get_session)

    return {
        'get_session': get_session,
        'ingest_file': None,
        'detect_format': detect_format,
        'Position': Position,
        'BankPosition': BankPosition,
        'position_repo': position_repo,
        'bankposition_repo': bankposition_repo,
        'ingest_repo': ingest_repo,
    }


def setup_app(app):
    """Register controller blueprints with injected dependencies."""
    container = create_container()
    from .controllers.ingest_controller import create_ingest_blueprint
    from .controllers.reporting_controller import create_reporting_blueprint

    ingest_bp = create_ingest_blueprint(container)
    reporting_bp = create_reporting_blueprint(container)

    app.register_blueprint(ingest_bp)
    app.register_blueprint(reporting_bp)
