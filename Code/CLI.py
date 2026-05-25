from __future__ import annotations

import json
import time
from typing import TYPE_CHECKING
from socket import socket as socket_type
import config
import random

if TYPE_CHECKING:
    from libs.networking.Listener import Listener
    from Gossip import GossipManager
    from ConsensusManager import ConsensusManager

MEME_DELAY = 10 # in seconds

class CLI:
    network: Listener
    gossip_manager: GossipManager
    consensus_manager: ConsensusManager
    peer_sock: socket_type
    meme_mode: bool

    def __init__(self, network: Listener, gossip_manager: GossipManager, consensus_manager: ConsensusManager, peer_sock: socket_type):
        self.network = network
        self.gossip_manager = gossip_manager
        self.consensus_manager = consensus_manager
        self.peer_sock = peer_sock
        self.meme_mode = False
        self.meme_timeout = time.time()
        # setup our listener
        self.network.add_tcp_socket(config.cli_ip, config.cli_port)

        self.network.add_callback_tcp("127.0.0.1", config.cli_port, self.recv_msg)
        self.network.add_tick_callback(self.tick)

    def tick(self):
        curr = time.time()
        if self.meme_mode and curr - self.meme_timeout >= MEME_DELAY:
            self.meme_timeout = time.time()
            # create our word to add and set it
            index = random.randint(0,4)

            config.words[index] = config.meme
            config.words_last_set[index] = time.time()
            sent_msg = {"command": "SET", "index": index, "value": config.meme}
            sent_msg = json.dumps(sent_msg)

            print("Setting words for all")
            for node_key in self.gossip_manager.node_list:
                node = self.gossip_manager.node_list[node_key]
                self.network.send_message_udp(sent_msg, self.peer_sock, node.ip, node.port)

            peers = list(self.gossip_manager.node_list.keys())
            om_level = config.om_level
            due = time.time() + 5
            self.consensus_manager.send_consensus(om_level, due, index, config.words[index], peers=peers)


    def recv_msg(self, sock: socket_type, sockaddr, msg: str):
        args = msg.strip().split(" ")

        if args[0] == "consensus":
            msg = "cool mannn"
            if len(args) != 2:
                msg = "Please ensure you send me two arguments"
            else:
                try:
                    index = int(args[1])
                    if index > 4 or index < 0:
                        msg = "Please keep the index as a valid range between 0 and 4 as all things should be"
                    else:
                        msg = "Consensus launched!"
                        # todo implement starting a consensus

                        peers = list(self.gossip_manager.node_list.keys())
                        om_level = config.om_level
                        due = time.time() + config.CONSENSUS_START_DEADLINE

                        self.consensus_manager.send_consensus(om_level, due, index, config.words[index], peers=peers)
                except ValueError:
                    msg = "Please send me a valid int"
            self.network.send_message_tcp(msg, sock)
        elif args[0] == "exit":
            self.network.remove_connection(sock)
        elif args[0] == "set":
            if len(args) < 3:
                msg = "Please provide at least the 3 arguments for set provide an index and word"
                self.network.send_message_tcp(msg, sock)
                return
            try:
                index = int(args[1])
                if index > 4 or index < 0:
                    msg = "Please keep the index as a valid range between 0 and 4 as all things should be"
                    self.network.send_message_tcp(msg, sock)
                    return
                # remove our command args
                arg1 = args.copy()
                arg1.pop(0)
                arg1.pop(0)
                # create our word to add and set it
                remaining_word = " ".join(arg1)
                config.words[index] = remaining_word
                config.words_last_set[index] = time.time()

                # prepare our message to send to the world
                sent_msg = {"command": "SET", "index": index, "value": remaining_word}
                sent_msg = json.dumps(sent_msg)
                print("Setting words for all")
                for node_key in self.gossip_manager.node_list:
                    node = self.gossip_manager.node_list[node_key]
                    self.network.send_message_udp(sent_msg, self.peer_sock, node.ip, node.port)
                # send our acknowledgement to the console
                msg = "We have set the word you suggested. Let the message salad begin!"
                self.network.send_message_tcp(msg, sock)
            except ValueError:
                msg = "well please give me a valid number in set 'set num words'"
                self.network.send_message_tcp(msg, sock)
        elif args[0] == "truth":
            msg = "Fine.. I shall provide truths..."
            config.lying = 0
            self.network.send_message_tcp(msg, sock)
        elif args[0] == "lie":
            msg = "All right we shall begin the lies!"
            config.lying = 1
            self.network.send_message_tcp(msg, sock)
        elif args[0] == "memeToggle":
            self.meme_mode = not self.meme_mode
            msg = "Let the memes begin"
            self.network.send_message_tcp(msg, sock)
        else:
            msg = "Invalid Command Please choose a implemented command. as noted in the readme.md"
            self.network.send_message_tcp(msg, sock)
