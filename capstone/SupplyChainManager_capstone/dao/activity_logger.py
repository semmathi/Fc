from datetime import datetime, timezone
from util.mongo_connection import MongoConnection

class ActivityLogger:
    """MongoDB audit trail. Logging failures are reported but do not undo committed SQL work."""
    def log(self, operation_name, record_id, actor, details=None):
        try:
            MongoConnection.get_database()['activity_log'].insert_one({
                'operation_name': operation_name, 'related_record_id': str(record_id),
                'actor': actor or 'SYSTEM', 'occurred_at': datetime.now(timezone.utc),
                'details': details or {}
            })
        except Exception as exc:
            print(f"[Activity-log warning] SQL operation succeeded, but MongoDB logging failed: {exc}")
    def find(self, record_id=None, start=None, end=None):
        query={}
        if record_id is not None: query['related_record_id']=str(record_id)
        if start or end:
            query['occurred_at']={}
            if start: query['occurred_at']['$gte']=start
            if end: query['occurred_at']['$lte']=end
        return list(MongoConnection.get_database()['activity_log'].find(query).sort('occurred_at',1))
    def counts_by_operation(self):
        return list(MongoConnection.get_database()['activity_log'].aggregate([{'$group':{'_id':'$operation_name','count':{'$sum':1}}},{'$sort':{'_id':1}}]))
