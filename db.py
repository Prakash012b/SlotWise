import os
import mysql.connector


def get_db_connection():
    # Read database settings from environment variables.
    # These values allow local and Docker connections.

    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3307")),
        database=os.getenv("DB_NAME", "slotwise"),
        user=os.getenv("DB_USER", "slotwise_user"),
        password=os.getenv("DB_PASSWORD", "slotwise_password")
    )

    return connection
