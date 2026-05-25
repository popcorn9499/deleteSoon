import sys

from CLI import CLI
from ConsensusManager import ConsensusManager
from Dispatcher import Dispatcher
from Gossip import GossipManager
from libs.networking.Listener import Listener
import config
from WebExecutor import WebExectutor
from socket import socket as socket_type


# grab arguments
def getArgPos(findMe):
    args = sys.argv
    result = -1
    try:
        result = args.index(findMe)
    except:
        pass
    return result


def portRangeCheck(port):
    if port < 0 or port > 65535:
        print("port out of range")
        exit(1)


args = sys.argv
if len(args) > 1:
    peer_port = config.peer_port
    web_port = config.website_port
    cli_port = config.cli_port
    cli_arg = getArgPos("-cli")
    web_arg = getArgPos("-web")
    if cli_arg != 1 and web_arg != 1:
        try:
            peer_port = int(args[1])
            args.pop(1)
        except ValueError:
            print("please note that you did not put the peer on a valid port. it must be a integer")
            exit()

    cli_arg = getArgPos("-cli")
    web_arg = getArgPos("-web")
    # get our cli port
    if cli_arg > -1:
        try:
            cli_port = int(args[cli_arg+1])
        except ValueError:
            print("please ensure the cli port is a integer")
            exit(1)
        except IndexError:
            print("When giving the cli arg ensure to put the port after '-cli 25565' for example")
            exit(1)
    if web_arg > -1:
        try:
            web_port = int(args[web_arg+1])
        except ValueError:
            print("please ensure the web port is a integer")
            exit(1)
        except IndexError:
            print("When giving the cli arg ensure to put the port after '-web 25565' for example")
            exit(1)

    portRangeCheck(peer_port)
    portRangeCheck(web_port)
    portRangeCheck(cli_port)

    config.peer_port = peer_port
    config.website_port = web_port
    config.cli_port = cli_port

# main program setup

network = Listener(config.TICK_TIME)

peer_con: socket_type = network.add_udp_socket(config.peer_ip, config.peer_port)

network.add_tcp_socket(config.website_ip, config.website_port)

gossip_manager = GossipManager(peer_con, network)

consensus_manager = ConsensusManager(network, gossip_manager, peer_con)

dispatcher = Dispatcher(network, gossip_manager, consensus_manager)

web_executor = WebExectutor(network, gossip_manager)

cli = CLI(network, gossip_manager, consensus_manager, peer_con)

# todo how do we sort out this memory error??
# try:
print("Starting to listen")
network.start_listening()
# except MemoryError as e:
#     print("WHAT THE HELL HOW DID WE MEM ERROR [{0}]".format(e))

