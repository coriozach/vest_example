from flask import Flask, request, jsonify
from datetime import datetime
from sqlalchemy import func

from .models import Base, Position, BankPosition
from .db import init_db, get_session, engine
from .bootstrap import setup_app

def create_app(config=None):
    app = Flask(__name__)
    if config:
        app.config.update(config)

    # initialize DB
    init_db(Base)
    # initialize controllers and register routes (dependency injection)
    setup_app(app)

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(port=5000)
