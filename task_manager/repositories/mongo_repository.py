
from pymongo.database import Database
from bson import ObjectId
from typing import Optional, List


class MongoTaskRepository:
    def __init__(self, database: Database) -> None:
        self.collection = database["tasks"]

    def create_task(self, data: dict) -> str:
        result = self.collection.insert_one(data)
        return str(result.inserted_id)

    def get_task_by_id(self, task_id: str) -> Optional[dict]:
        result = self.collection.find_one({
            "_id": ObjectId(task_id)
        })
        return result

    def delete_task(self, task_id: str) -> bool:
        result = self.collection.delete_one({
            "_id": ObjectId(task_id)
        })
        return result.deleted_count > 0

    def aggregate_by_tags(self) -> List[dict]:
        pipeline = [
            {"$unwind": "$tags"},
            {
                "$group": {
                    "_id": "$tags",
                    "count": {"$sum": 1}
                }
            }
        ]

        return list(self.collection.aggregate(pipeline))

