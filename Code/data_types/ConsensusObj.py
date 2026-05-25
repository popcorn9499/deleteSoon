class ConsensusObj:
    om: int
    index: int
    value: str
    peers: list[str]
    message_id: str
    due: float

    def __init__(self, om: int, index: int, value: str, peers: list[str], message_id: str, due: float):
        self.om = om
        self.index = index
        self.value = value
        self.peers = peers.copy()
        self.message_id = message_id
        self.due = due


class ConsensusReplyObj:
    value: str
    reply_to: str

    def __init__(self, value: str, reply_to: str):
        self.value = value
        self.reply_to = reply_to
