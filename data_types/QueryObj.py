class QueryObj:
    def __init__(self):
        pass

class QueryReplyObj:
    database: list[str]

    def __init__(self, database: list[str]):
        self.database = database.copy()