class GossipObj:
    host: str
    port: int
    name: str
    message_id: str

    def __init__(self, host: str, port: int, name: str, message_id: str):
        self.host = host
        self.port = port
        self.name = name
        self.message_id = message_id


class GossipReplyObj:
    host: str
    port: int
    name: str

    def __init__(self, host: str, port: int, name: str):
        self.host = host
        self.port = port
        self.name = name
