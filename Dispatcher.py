from __future__ import annotations

import time
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from ConsensusManager import ConsensusManager
    from Gossip import GossipManager

import socket
from typing import Union, Callable

import config
from data_types.ConsensusObj import ConsensusObj, ConsensusReplyObj
from data_types.GossipObj import GossipObj, GossipReplyObj
from data_types.QueryObj import QueryObj
from data_types.SetObj import SetObj
from libs.networking.Listener import Listener
from socket import socket as socket_type
import json

class Dispatcher:
    network: Listener
    gossip: GossipManager
    consensus_manager: ConsensusManager
    msg_map: dict[str, Union[None, Callable]]


    def __init__(self, network: Listener, gossip: GossipManager, consesnus_manager: ConsensusManager):
        self.network = network
        self.gossip = gossip
        self.consensus_manager = consesnus_manager

        self.msg_map: dict[str, Union[None, callable]] = {
            "CONSENSUS": self.consensus_manager.consenesus_msg,
            "CONSENSUS-REPLY": self.consensus_manager.consensus_reply_msg,
            "QUERY": self.query_cmd,
            "QUERY-REPLY": self.stub,
            "GOSSIP": self.gossip.recv_gossip,
            "GOSSIP_REPLY": self.gossip.recv_gossip_reply,
            "SET": self.set_cmd
        }
        self.network.add_callback_udp(config.peer_ip, config.peer_port, self.recv_msg)
        self.network.add_callback_con_error(config.peer_ip, socket.SocketKind.SOCK_DGRAM, config.peer_port, self.con_error)

    def con_error(self, addr):
        # todo regen the socket if this dies
        print("our main socket has died panic! {0}".format(addr))

    def stub(self, sock: socket_type, sockaddr, data):
        print("Unhandled function")

    def recv_msg(self, sock: socket_type, sockaddr, msg: str):
        print(msg)
        try:
            json_msg = json.loads(msg)
        except json.JSONDecodeError as e:
            print("Invalid JSON received: ", e)
            return
        try:
            # handling to ensure we dont get a string or some other weird data type
            if type(json_msg) is str:
                print("Malformed json message. still string")
                return

            if type(json_msg) is not dict:
                print("Malformed json message. not dictionary")
                return

           
            if "command" not in json_msg:
                print("Malformed JSON message, command missing")
                return

            

            if json_msg["command"] == "GOSSIP":
                print("[{0}]: {1}".format(sockaddr, msg))
                self.handle_gossip(sock, sockaddr, json_msg)
            elif json_msg["command"] == "GOSSIP_REPLY":
                print("[{0}]: {1}".format(sockaddr, msg))
                self.handle_gossip_reply(sock, sockaddr, json_msg)
            elif json_msg["command"] == "CONSENSUS":
                self.handle_consensus(sock, sockaddr, json_msg)
            elif json_msg["command"] == "CONSENSUS-REPLY":
                print("[{0}]: {1}".format(sockaddr, msg))
                self.handle_consensus_reply(sock, sockaddr, json_msg)
            elif json_msg["command"] == "SET":
                self.handle_set(sock, sockaddr, json_msg)
            elif json_msg["command"] == "QUERY": 
                self.handle_query(sock, sockaddr, json_msg)
        except TypeError:
            print("Well we hit something weird due to malformed messages")
            return
            

    def handle_gossip(self, sock: socket_type, sockaddr, json_msg: dict):
        print("handle_gossip")
        if "messageID" not in json_msg:
            print("Malformed JSON message, message_id missing");
            return

        if type(json_msg["messageID"]) is not str:
            print("Malformed JSON message, messageID not str")
            return
        try:
            addr: str = self._gossip_check(json_msg)
        except MalformedJson:
            return
        except MalformedIP:
            return
        except MalformedPort:
            return

        # if we have gotten here every check has passed
        gossip = GossipObj(addr, json_msg["port"], json_msg["name"], json_msg["messageID"])

        self.msg_map["GOSSIP"](sock, sockaddr, gossip)

    def handle_gossip_reply(self, sock: socket_type, sockaddr, json_msg: dict):
        print("handle gossip reply")
        try:
            addr: str = self._gossip_check(json_msg)
        except MalformedJson:
            return
        except MalformedIP:
            return
        except MalformedPort:
            return

        # if we have gotten here every check has passed
        gossip = GossipReplyObj(addr, json_msg["port"], json_msg["name"])

        self.msg_map["GOSSIP_REPLY"](sock, sockaddr, gossip)

    def handle_set(self, sock:socket_type, sockaddr, json_msg: dict):
        print("Handle set")
        if "index" not in json_msg:
            print("Malformed JSON message, index missing")
            return

        if type(json_msg["index"]) is not int:
            print("Malformed json message, index not int")
            return

        if "value" not in json_msg:
            print("Malformed JSON message, value missing")
            return

        if type(json_msg["value"]) is not str:
            print("Malformed JSON message, value not str")
            return

        set_obj = SetObj(json_msg["index"], json_msg["value"])
        self.msg_map["SET"](sock, sockaddr, set_obj)

    def handle_query(self, sock: socket_type, sockaddr, json_msg: dict):
        print("handle query")
        query = QueryObj()
        self.msg_map["QUERY"](sock, sockaddr, query)

    def handle_consensus(self, sock: socket_type, sockaddr, json_msg: dict):
        print("handle consensus")
        if "OM" not in json_msg:
            print("Malformed JSON message, OM missing")
            return

        if "index" not in json_msg:
            print("Malformed JSON message, index missing")
            return

        if "value" not in json_msg:
            print("Malformed JSON message, value missing")
            return

        if "peers" not in json_msg:
            print("Malformed JSON message, peers missing")
            return

        if "messageID" not in json_msg:
            print("Malformed JSON message, messageID missing")
            return

        if "due" not in json_msg:
            print("Malformed JSON message, due missing")
            return

        # check types
        if type(json_msg["OM"]) is not int:
            print("Malformed JSON message, OM not int")
            return

        if type(json_msg["index"]) is not int:
            print("Malformed JSON message, index not int")
            return

        if type(json_msg["value"]) is not str:
            print("Malformed JSON message, value not str")
            return

        if type(json_msg["peers"]) is not list:
            print("Malformed JSON message, peers not list[str]")
            return

        for addr in json_msg:
            if type(addr) is not str:
                print("Malformed JSON message, peers not list[str]")
                return

        if type(json_msg["messageID"]) is not str:
            print("Malformed JSON message, messageID not str")
            return

        if type(json_msg["due"]) is not float:
            print("Malformed JSON message, due not float")
            return

        peers = []
        # check ips
        for host in json_msg["peers"]:
            # generate ip host name
            if type(host) is not str:
                print("Malformed IP/hostname")
                return
            try:
                inf = host.split(":")
                if len(inf) < 2:
                    print("Malformed IP/hostname")
                    return
                if type(inf[0]) is not str:
                    print("Malformed IP/hostname")
                    return
                addr = socket.gethostbyname(inf[0])
                addr = self.gossip.get_node_addr(addr, int(inf[1]))
                peers.append(addr)
            except socket.gaierror:
                print("Malformed IP/hostname")
                return
            except ValueError:
                print("Malformed IP/hostname")
                return


        consensus_obj = ConsensusObj(json_msg["OM"], json_msg["index"], json_msg["value"], peers, json_msg["messageID"], json_msg["due"])
        if consensus_obj.message_id not in self.consensus_manager.recieved_consensus:
            print("[{0}]: {1}".format(sockaddr, json.dumps(json_msg)))
        
        self.msg_map["CONSENSUS"](sock, sockaddr, consensus_obj)

    def handle_consensus_reply(self, sock: socket_type, sockaddr, json_msg: dict):
        print("consensus reply")
        if "value" not in json_msg:
            print("Malformed JSON message, value missing")
            return

        if "reply-to" not in json_msg:
            print("Malformed JSON message, reply-to missing")
            return

        # handle type checking
        if type(json_msg["value"]) is not str:
            print("Malformed JSON message, value not str")
            return

        if type(json_msg["reply-to"]) is not str:
            print("Malformed JSON message, reply-to not str")
            return

        # actual handling

        consensus_reply = ConsensusReplyObj(json_msg["value"], json_msg["reply-to"])
        self.msg_map["CONSENSUS-REPLY"](sock, sockaddr, consensus_reply)

    def _gossip_check(self, json_msg: dict) -> str:
        if "host" not in json_msg:
            print("Malformed JSON message, host missing")
            raise MalformedJson()

        if "port" not in json_msg:
            print("Malformed JSON message, port missing")
            raise MalformedJson()

        if "name" not in json_msg:
            print("Malformed JSON message, name missing")
            raise MalformedJson()

        if type(json_msg["port"]) is not int:
            print("Malformed JSON message, port not int")
            raise MalformedJson()

        if type(json_msg["host"]) is not str:
            print("Malformed JSON message, host not str")
            raise MalformedJson()

        if type(json_msg["name"]) is not str:
            print("Malformed JSON message, name not str")
            raise MalformedJson()

        # generate ip host name
        try:
            addr = socket.gethostbyname(json_msg["host"])
        except socket.gaierror:
            print("Malformed IP/hostname")
            raise MalformedIP()

        if json_msg["port"] > 65535 or json_msg["port"] < 1:
            print("Invalid port number")
            raise MalformedPort()

        return addr

    def set_cmd(self, sock, sockaddr, set_obj):
        if set_obj.index >= len(config.words) or set_obj.index < 0:
            print("Invalid set index")
            return
        
        config.words_last_set[set_obj.index] = time.time()
        value = set_obj.value
        if config.lying > 0:
            # todo implement a cool configurable lie here
            value = config.lie_word
        config.words[set_obj.index] = value

    def query_cmd(self, sock, sockaddr, query_obj):
        if config.lying > 0:
            # todo implement a cool configurable lie here
            value = config.lie_word
        msg = {"command": "QUERY-REPLY", "database": config.words.copy()}
        self.network.send_message_udp(json.dumps(msg), sock, sockaddr[0], sockaddr[1])

class MalformedJson(Exception):
    pass


class MalformedIP(Exception):
    pass


class MalformedPort(Exception):
    pass
