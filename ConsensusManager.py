from __future__ import annotations

from typing import TYPE_CHECKING

from data_types.ConsensusObj import ConsensusObj, ConsensusReplyObj

if TYPE_CHECKING:
    from libs.networking.Listener import Listener
    from Gossip import GossipManager

from typing import Union
from data_types.ConsensusDataClass import ConsensusData

import json

import config
from Node import Node

from socket import socket as socket_type
import time

MAX_RECIEVED_CONSENSUS = 1000


# todo make listener tick go back up to normal eventually
class ConsensusManager:
    network: Listener
    gossip_manager: GossipManager
    # uuid, consensus data
    current_consensus: dict[str, ConsensusData]
    # list of uuids to ignore
    recieved_consensus: list[str]
    sock: socket_type

    def __init__(self, network: Listener, gossip_manager: GossipManager, sock: socket_type):
        self.network = network
        self.gossip_manager = gossip_manager
        self.current_consensus = {}
        self.sock = sock
        self.recieved_consensus = []
        self.network.add_tick_callback(self.consensus_cull_tick)

    '''
    add our received consensus id just so we dont overflow buffers causing memory errors
    '''
    def _add_recieved_consensus(self, consensus: str):
        while len(self.recieved_consensus) > MAX_RECIEVED_CONSENSUS:
            self.recieved_consensus.pop()

        self.recieved_consensus.append(consensus)


    '''
    handle our consenuses messages
    '''
    def consenesus_msg(self, sock: socket_type, addr: tuple[str, int], consensus: ConsensusObj):
        # ignore consensus with uuids we have seen
        if consensus.message_id in self.recieved_consensus:
            return

        self._add_recieved_consensus(consensus.message_id)

        curr = time.time()
        print("this consensus is due in {0}".format(consensus.due - curr))

        peers = consensus.peers.copy()

        reply_to_ip = addr[0]
        reply_to_port = addr[1]

        # remove ourself since we dont participate in the consensus
        my_addr = self.gossip_manager.get_node_addr(self.network._get_local_ip(), self.sock.getsockname()[1])
        if my_addr in peers:
            peers.remove(my_addr)

        # so we dont keep sending back to the one who sent to us
        node_sent_addr = self.gossip_manager.get_node_addr(reply_to_ip, reply_to_port)
        if node_sent_addr in peers:
            peers.remove(node_sent_addr)

        # calculate the next consensus om level
        om_level = consensus.om - 1
        if consensus.om == 0:
            self.consensus_reply(addr, consensus.value, consensus.message_id)
        else:
            print("Recieved om level: {0}, determined om level {1}".format(consensus.om, om_level))
            old_id = consensus.message_id
            curr = time.time()
            self.send_consensus(om_level, curr + ((consensus.due - curr) * config.CONSENSUS_DEADLINE), consensus.index,
                                consensus.value,
                                old_id=consensus.message_id, reply_to_ip=reply_to_ip, reply_to_port=reply_to_port, peers=peers)

    '''
    code to manage sending a consensus giving the correct data
    '''
    def send_consensus(self, om_level: int, due_date: float, index: int, value: str, old_id: str = "",
                       reply_to_ip: str = "", reply_to_port: int = 0, peers: list[str] = []):

        if config.lying > 0:
            # todo implement a cool configurable lie here
            value = config.lie_word

        data = ConsensusData(peers, om_level, due_date, index, value,
                             old_id=old_id, reply_to_ip=reply_to_ip, reply_to_port=reply_to_port)
        # add our consensus to our currently going consensuses
        self.current_consensus[data.new_id] = data

        # adjust our current tick time accordingly
        self.set_tick_time()

        data.sent_to = peers
        # create our message to send to EVERYONE
        msg = data.consensus_to_json()
        # send off the consensus
        print("Sent consensus to {0} nodes".format(len(peers)))
        for node in peers:
            addr = node.split(":")
            # self.sock.sendto(msg.encode('utf-8'), (addr[0], int(addr[1])))
            self.network.send_message_udp(msg, self.sock, addr[0], int(addr[1]))
            
    '''
    handle recieving our consensus replies
    '''
    def consensus_reply_msg(self, sock: socket_type, addr: tuple[str, int], consensus: ConsensusReplyObj):
        
        
        if consensus.reply_to not in self.current_consensus:
            print("We don't have that consensus. maybe you were too late!")
            return

        addr_key = self.gossip_manager.get_node_addr(addr[0], addr[1])
        
        cur_consensus = self.current_consensus[consensus.reply_to]

        # set our word we know to this
        if addr_key in self.gossip_manager.node_list:
            self.gossip_manager.node_list[addr_key].words[cur_consensus.index] = consensus.value

        if addr_key in cur_consensus.replies:
            print("Stop repeating yourself we already heard your reply..")
            return

        if addr_key not in cur_consensus.sent_to:
            print("Well we didnt even ask for this consenuss")
            return

        cur_consensus.add_reply(addr, consensus.value)
        
    '''
    sending consensus replies
    '''
    def consensus_reply(self, addr, value: str, consensus_id: str):
        if config.lying > 0:
            # todo implement a cool configurable lie here
            value = config.lie_word
        msg = {"command": "CONSENSUS-REPLY", "value": value, "reply-to": consensus_id}
        self.network.send_message_udp(json.dumps(msg), self.sock, addr[0], addr[1])

    '''
    determines the tick time we use for our timeout in the listener
    '''
    def set_tick_time(self):
        tick = self.network.tick_time
        curr = time.time()
        for key in self.current_consensus:
            consensus = self.current_consensus[key]
            due_time = consensus.due - curr
            if due_time <= 0:
                # handle a negative due time so we don't break the code
                self.network.tick_time = max(tick, 0.01)
            else:
                self.network.tick_time = min(tick, due_time)
        # set our tick time back to normal if we are done
        if len(self.current_consensus) == 0:
            self.network.tick_time = config.TICK_TIME

    # overdue consensus happens here
    def consensus_cull_tick(self):
        # stores all the keys for consensus to delete
        done_consensus = []
        for key in self.current_consensus:
            consensus = self.current_consensus[key]
            if consensus.is_ready():
                word = consensus.get_vote()
                # todo what should i even do here?
                # if we find nothing go to the next
                if word is None:
                    word = config.words[consensus.index]
                if consensus.reply_to_ip == "" and consensus.reply_to_port == "" and consensus.old_id == "":

                    print("We have received our consensus")
                    config.words_last_set[consensus.index] = time.time()
                    config.words_last_consensus[consensus.index] = time.time()
                    config.words[consensus.index] = word
                else:
                    # todo i believe this might be correct. look into when to set ur own words
                    config.words_last_set[consensus.index] = time.time()
                    config.words_last_consensus[consensus.index] = time.time()
                    config.words[consensus.index] = word
                    print("replying to consensus")
                    # send off the consensus reply
                    addr = (consensus.reply_to_ip, consensus.reply_to_port)
                    self.consensus_reply(addr, word, consensus.old_id)
                    # mark for deletion
                    done_consensus.append(key)

        for key in done_consensus:
            self.current_consensus.pop(key)
        # adjust our current tick time accordingly
        self.set_tick_time()

    @staticmethod
    def calculate_om_level(num_peers: int) -> int:
        return int(num_peers / 3)

    @staticmethod
    def calculate_peers(gossip_manager: GossipManager):
        config.num_peers = len(gossip_manager.node_list)

        # calculate om level
        config.om_level = ConsensusManager.calculate_om_level(config.num_peers)
