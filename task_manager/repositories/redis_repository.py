import redis

class RedisRepository:
    def __init__(self, client: redis.Redis) -> None:
        self.client = client

    def set_user(self, user_id: int, full_name: str) -> None:
        set_key = create_user_key(user_id)
        self.client.set(set_key, full_name)

    def get_user(self, user_id: int) -> str | None:
        get_key = create_user_key(user_id)
        return self.client.get(get_key)

    def delete_user(self, user_id: int) -> None :
        delete_key = create_user_key(user_id)
        self.client.delete(delete_key)


def create_user_key(user_id: int) -> str:
    return "user:" + str(user_id)