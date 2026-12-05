import mysql.connector
from flask import current_app, g


def get_db():
    """Return one MySQL connection for the current Flask request context."""
    connection = g.get("db_connection")
    if connection is None:
        connection = mysql.connector.connect(
            host=current_app.config["DB_HOST"],
            port=current_app.config["DB_PORT"],
            database=current_app.config["DB_NAME"],
            user=current_app.config["DB_USER"],
            password=current_app.config["DB_PASSWORD"],
            connection_timeout=current_app.config["DB_CONNECT_TIMEOUT"],
            autocommit=False,
        )
        g.db_connection = connection
    return connection


def close_db(_error=None):
    connection = g.pop("db_connection", None)
    if connection is not None:
        connection.close()


def init_app(app):
    app.teardown_appcontext(close_db)
