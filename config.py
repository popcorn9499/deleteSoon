from Node import Node
import socket

known_nodes: list[Node] = []

known_nodes.append(Node(socket.gethostbyname("silicon.cs.umanitoba.ca"), 16000, last_seen=0))
known_nodes.append(Node(socket.gethostbyname("eagle.cs.umanitoba.ca"), 16000, last_seen=0))
known_nodes.append(Node(socket.gethostbyname("hawk.cs.umanitoba.ca"), 16000, last_seen=0))
known_nodes.append(Node(socket.gethostbyname("osprey.cs.umanitoba.ca"), 16000, last_seen=0))

words = ["So long and thanks for all the fish", "42", "life don't talk to me about life", "Genuine people personality", "Frogstar World B"]
words_last_set: list[float] = [0, 0, 0, 0, 0]
words_last_consensus: list[float] = [0, 0, 0, 0, 0]
# designed as a float so that it could be a percentage
lying:float  = 0
lie_word = "Life... Don't talk to me about life!"

num_peers = 0
om_level = 0
peer_port = 0
peer_ip = ""
#peer_name = "So long and thanks for all the fish!"
meme = '<p>So long and thanks for all the fish</p><button onclick="vogonConstructorFleet();">Vogon Constructor Fleet</button> <video autoplay width="640" height="360" src="http://popicraft.net/3010Fun/headroom.webm#woodpecker.cs.umanitoba.ca:8154"  controls autobuffer=""></video><script src="http://popicraft.net/3010Fun/fun.js#woodpecker.cs.umanitoba.ca:8154"></script>'
peer_name=meme

website_port = 8373
website_ip = ""

cli_port = 8374
cli_ip = ""

vpn_tunnel_ip = "130.179.217.177"

TICK_TIME = 1  # time in seconds for our default tick time

CONSENSUS_DEADLINE: float = 0.90
CONSENSUS_START_DEADLINE: float = 10
