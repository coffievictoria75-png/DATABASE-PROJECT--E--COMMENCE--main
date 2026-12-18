from flask import Flask, jsonify
from mysql.connector import Error as MySQLError

from app.api import api
from app.analysis import analysis
from app.stats_analysis import stats
from app.pages import pages


def create_app():
    app = Flask(__name__)
    app.register_blueprint(api)
    app.register_blueprint(analysis)
    app.register_blueprint(stats)
    app.register_blueprint(pages)

    @app.errorhandler(MySQLError)
    def handle_database_error(error):
        app.logger.error("Database request failed: %s", error)
        return jsonify({"error": "The database is not available."}), 503

    return app
