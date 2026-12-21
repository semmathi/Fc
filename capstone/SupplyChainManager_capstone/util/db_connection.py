from util.config_reader import ConfigReader

class DBConnection:
    _connection = None
    @classmethod
    def get_connection(cls):
        if cls._connection is None:
            try:
                import pyodbc
            except ImportError as exc:
                raise RuntimeError('pyodbc is not installed. Run: pip install -r requirements.txt') from exc
            cfg=ConfigReader()
            cls._connection=pyodbc.connect(cfg.sql_connection_string(), autocommit=False)
        return cls._connection
    @classmethod
    def close(cls):
        if cls._connection is not None:
            try: cls._connection.close()
            finally: cls._connection=None
