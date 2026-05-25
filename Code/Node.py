import time


class Node:
    ip: str
    port: int
    last_seen: float  # time
    name: str
    words: list[str]

    def __init__(self, ip: str, port: int, name: str = "unknown", last_seen: float = time.time()):
        self.ip = ip
        self.port = port
        self.name = name
        self.last_seen = last_seen
        self.words = ["N/A", "N/A", "N/A", "N/A", "N/A"]

    def standup(self):
        self.last_seen = time.time()

    def to_html(self):
        # todo fix everything for cross site scripting
        name = self.name.replace("<", "&lt;").replace(">", "&gt;")
        msg = "<tr><td>{name}</td><td>{host}</td><td>{word_1}</td><td" \
              ">{word_2}</td><td>{word_3}</td><td>{word_4}</td><td>{word_5}</td><td>{seconds_ago} secs ago <br>Timestamp " \
              "{last_seen}</td></tr>".format(name=name, host="{0}:{1}".format(self.ip, self.port),
                                             word_1=self.words[0], word_2=self.words[1], word_3=self.words[2],
                                             word_4=self.words[3], word_5=self.words[4], last_seen=self.last_seen,
                                             seconds_ago=round(time.time() - self.last_seen, 2))
        return msg
