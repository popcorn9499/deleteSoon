from __future__ import annotations
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
    pass

from ConsensusManager import ConsensusManager

import json

import config
from Node import Node
from data_types.GossipObj import GossipObj
from data_types.GossipObj import GossipReplyObj
from libs.networking.Listener import Listener
from socket import socket as socket_type
import time
import uuid
import random

MAX_GOSSIPS: int = 1000

GOSSIP_PERIOD: int = 60
MAX_GOSSIPS: int = 3
MAX_GOSSIP_REPLY: int = 5

GOSSIP_TIMEOUT: int = 120  # time in seconds


class GossipManager:
    # stores the message uuid  for a gossip
    gossip_list: list[str]
    node_list: dict[str, Node]
    network: Listener
    peer_sock: socket_type
    last_gossip: float
    last_culling: float
    peer_port: int

    def __init__(self, peer_sock: socket_type, network: Listener):
        self.gossip_list = []
        self.node_list = {}
        for node in config.known_nodes:
            addr = self.get_node_addr(node.ip, node.port)
            self.node_list[addr] = node
            node.standup()
        self.network = network

        self.last_gossip = time.time() - 2*GOSSIP_PERIOD
        self.peer_sock = peer_sock

        self.peer_port = self.peer_sock.getsockname()[1]

        self.last_culling = time.time()
        # connect up
        self.network.add_tick_callback(self.cull_timeout_nodes)
        self.network.add_tick_callback(self.send_gossip_tick)


    '''
    add gossip to our list of old gossips. if it grows too large we cull the oldest gossip
    '''
    def _add_gossip(self, gossip: str):
        while len(self.gossip_list) > MAX_GOSSIPS:
            self.gossip_list.pop(0)

        self.gossip_list.append(gossip)

    def recv_gossip_reply(self, sock: socket_type, addr: tuple[str, int], gossip: GossipReplyObj):
        self.add_node(gossip)

        # update nodes name if needed
        node_addr = self.get_node_addr(gossip.host, gossip.port)
        if node_addr in self.node_list:
            self.node_list[node_addr].name = gossip.name
            self.node_list[node_addr].standup()

        self.node_list[node_addr].standup()

    def recv_gossip(self, sock: socket_type, addr: tuple[str, int], gossip: GossipObj):
        print(gossip)

        # check if already recieved
        if gossip.message_id in self.gossip_list:
            return

        # send gossip message

        last_picked: list[Node] = []

        node_addr = self.get_node_addr(gossip.host, gossip.port)
        # send gossip reply
        if node_addr not in self.node_list:
            msg = {"command": "GOSSIP_REPLY", "host": self.network._get_local_ip(), "port": self.peer_port,
                   "name": config.peer_name}

            self.network.send_message_udp(json.dumps(msg), self.peer_sock, gossip.host, gossip.port)

        # add node and ensure it was already "picked"
        last_picked.append(self.add_node(gossip))

        # update nodes name if needed

        if node_addr in self.node_list:
            self.node_list[node_addr].name = gossip.name
            self.node_list[node_addr].standup()

        # add the node we recved from
        node_addr = self.get_node_addr(gossip.host, gossip.port)
        if node_addr in self.node_list:
            last_picked.append(self.node_list[node_addr])

        # setup to gossip the node across the network
        msg = {"command": "GOSSIP", "host": gossip.host, "port": gossip.port,
               "name": gossip.name, "messageID": gossip.message_id}

        for i in range(0, MAX_GOSSIP_REPLY):
            node = self._pick_random_node(last_picked)
            self.network.send_message_udp(json.dumps(msg), self.peer_sock, node.ip, node.port)
            last_picked.append(node)

        # update number of peers
        ConsensusManager.calculate_peers(self)

    '''
    adds a node to the great and powerful node_list
    '''
    def add_node(self, gossip: Union[GossipReplyObj, GossipObj]) -> Node:
        node_addr = self.get_node_addr(gossip.host, gossip.port)
        result: Node
        if node_addr not in self.node_list:
            # handle making known
            node = Node(gossip.host, gossip.port, gossip.name)
            self.node_list[node_addr] = node
            result = node
        else:
            result = self.node_list[node_addr]

        return result

    @staticmethod
    def get_node_addr(host, port):
        return "{0}:{1}".format(host, port)

    '''
    remove any timed out nodes
    '''
    def cull_timeout_nodes(self):
        curr_time = time.time()
        if curr_time - self.last_culling >= GOSSIP_TIMEOUT:
            remove_nodes: list[str] = []
            # pick nodes that are too old and mark for deletion
            for key, node in self.node_list.items():
                if curr_time - node.last_seen >= GOSSIP_TIMEOUT * 1.5:
                    print("Removing node {0}:{1}".format(node.ip, node.port))
                    remove_nodes.append(key)

            # remove  the actual node if it's too old
            for node_key in remove_nodes:
                self.node_list.pop(node_key)

            # update number of peers
            ConsensusManager.calculate_peers(self)

    '''
    handle sending out our own gossip
    '''
    def send_gossip_tick(self):
        curr_time = time.time()
        if curr_time - self.last_gossip >= GOSSIP_PERIOD:
            self.last_gossip = time.time()
            msg = {"command": "GOSSIP",
                   "host": self.network._get_local_ip(),
                   "port": self.peer_port,
                   "name": config.peer_name,
                   "messageID": str(uuid.uuid1())}

            # ensure known hosts are still in our list
            self._ensure_known_hosts()

            last_picked: list[Node] = []
            # add to gossip list, so we don't indefinitely respond to our own message
            self._add_gossip(msg["messageID"])
            # we pick 3 random nodes to gossip using and send our gossip out across the voids of time
            for i in range(0, MAX_GOSSIPS):
                node = self._pick_random_node(last_picked)
                self.network.send_message_udp(json.dumps(msg), self.peer_sock, node.ip, node.port)
                last_picked.append(node)
            # update number of peers
            ConsensusManager.calculate_peers(self)

    '''
    ensure our known hosts are always part of the list
    '''
    def _ensure_known_hosts(self):
        for node in config.known_nodes:
            addr = self.get_node_addr(node.ip, node.port)
            if addr not in self.node_list:
                self.node_list[addr] = node
                node.standup()

    '''
    pick a random node not in the last picked
    '''
    def _pick_random_node(self, last_picked: list[Node]) -> Node:
        picked: bool = False
        result: Node = self.node_list[list(self.node_list.keys())[0]]  # pick a node in case none was picked
        while not picked:
            index = random.randint(0, len(self.node_list) - 1)
            key = list(self.node_list.keys())[index]
            result = self.node_list[key]
            if result not in self.node_list:
                picked = True

        return result
