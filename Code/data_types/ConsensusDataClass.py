import uuid
import datetime
import time
from typing import Union
import json
import config


class ConsensusData:
    # Stores all the peer addresses that this consensus was tied to
    peers: list[str]
    om_level: int
    old_id: str
    new_id: str
    # stored using time
    time_started: float
    due: float
    index: int
    value: str
    reply_to_ip: str
    reply_to_port: int

    # store any addresses we sent to
    sent_to: list[str]
    # {addr, answer}
    replies: dict[str, str]

    def __init__(self, peers: list[str], om_level: int, due: float, index: int, value: str, old_id: str = "",
                 reply_to_ip: str = "", reply_to_port: int = 0) -> None:
        self.peers = peers.copy()
        self.om_level = om_level
        self.old_id = old_id
        self.due = due
        self.index = index
        self.value = value
        self.new_id = str(uuid.uuid1())

        self.time_started = time.time()
        self.reply_to_ip = reply_to_ip
        self.reply_to_port = reply_to_port

        # stores the node address
        self.sent_to = []
        # stores the node address then the value decided on
        self.replies: dict[str, str] = {}


    '''
    adds a consensus reply to our replies so that we know if it was reasponded and the word value
    '''
    def add_reply(self, addr: tuple[str, int], value):
        # note this could have checked reply to addr as well
        address = "{0}:{1}".format(addr[0], addr[1])
        if address not in self.replies:
            self.replies[address] = value

    def is_ready(self) -> bool:
        all_replies = True
        # ensure all the nodes sent to have responded
        for key in self.sent_to:
            all_replies = all_replies and key in self.replies

        if len(self.sent_to) == 0:
            print("WHAT THE FUCK??")

        curr = time.time()
        # check if we are overdue
        # print("Curr: {0}".format(datetime.datetime.fromtimestamp(curr)))
        # print("Due:  {0}".format(datetime.datetime.fromtimestamp(self.due)))
        due_time = curr >= self.due
        ready = all_replies or due_time
        if ready:
            print("Starting consensus reply. Replies Expected: {3}, Num Replies: {2}, All reply: {0}, due: {1}".format(all_replies, due_time, len(self.replies), len(self.sent_to)))
        return ready

    '''
    handles finding the majority vote from the replies
    '''
    def get_vote(self) -> Union[str, None]:
        # count all results
        results: dict[str, int] = {}
        for key in self.replies:
            word = self.replies[key]
            if word not in results:
                results[word] = 0
            results[word] += 1
        # guard against receiving nothing
        if len(results) == 0:
            return None

        # calculate our majority word
        majority_word = None
        for word in results:
            # prevent upset crashes
            if majority_word == None:
                majority_word = word
            if results[majority_word] < results[word]:
                majority_word = word

        return word

    # responds with a due amount that's slightly less than what they expect so variation doesn't fuck us!
    def get_response_time(self) -> float:
        curr = time.time()
        return curr + (self.due - curr) * config.CONSENSUS_DEADLINE

    def consensus_to_json(self) -> str:
        msg = {"command": "CONSENSUS", "OM": self.om_level, "index": self.index, "value": self.value,
               "peers": self.peers,
               "messageID": self.new_id, "due": self.get_response_time()}
        return json.dumps(msg)

    def consensus_reply_to_json(self) -> str:
        msg = {"command": "CONSENSUS-REPLY", "value": self.value, "reply-to": self.old_id}
        return json.dumps(msg)