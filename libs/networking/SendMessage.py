# store details on a message that will be sent
from socket import socket as socket_type
class SendMessage:
    '''
    ip and port being the address to send to
    '''
    def __init__(self, ip: str, port: int, sock: socket_type, message: str):
        self.ip = ip
        self.port = port
        self.message = message
        self.encoded_msg = message.encode("utf-8")
        self.sent_bytes = 0
        self.sock = sock
