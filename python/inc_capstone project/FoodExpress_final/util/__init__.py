import configparser
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class PropertyUtil:
    @staticmethod
    def get_property_string(path=ROOT / "db.properties"):
        config = configparser.ConfigParser(interpolation=None)
        if not config.read(path):
            raise FileNotFoundError(path)
        return ";".join(f"{k}={v}" for k, v in config["mysql"].items())


class DBConnection:
    """Thread-safe pooled MySQL connections; each worker thread gets its own connection."""
    pool = None
    _local = threading.local()
    _pool_lock = threading.Lock()

    @staticmethod
    def _settings():
        args = dict(p.split("=", 1) for p in PropertyUtil.get_property_string().split(";"))
        args["port"] = int(args["port"])
        return args

    @classmethod
    def get_connection(cls, use_database=True):
        import mysql.connector
        if not use_database:
            # Used only by schema initialisation, before the application pool is needed.
            args = cls._settings()
            args.pop("database", None)
            return mysql.connector.connect(**args, autocommit=True)
        connection = getattr(cls._local, "connection", None)
        if connection is not None and connection.is_connected():
            return connection
        with cls._pool_lock:
            if cls.pool is None:
                from mysql.connector.pooling import MySQLConnectionPool
                cls.pool = MySQLConnectionPool(pool_name="foodexpress_pool", pool_size=10,
                                               pool_reset_session=True, autocommit=True, **cls._settings())
        cls._local.connection = cls.pool.get_connection()
        return cls._local.connection
