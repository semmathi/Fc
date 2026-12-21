from util.config_reader import ConfigReader

class MongoConnection:
    _client=None
    @classmethod
    def get_database(cls):
        try:
            from pymongo import MongoClient
        except ImportError as exc:
            raise RuntimeError('pymongo is not installed. Run: pip install -r requirements.txt') from exc
        cfg=ConfigReader()
        if cls._client is None:
            cls._client=MongoClient(cfg.get('mongodb','uri','mongodb://localhost:27017/'), serverSelectionTimeoutMS=2500)
        return cls._client[cfg.get('mongodb','database','supply_chain_activity')]
    @classmethod
    def close(cls):
        if cls._client is not None:
            cls._client.close(); cls._client=None
