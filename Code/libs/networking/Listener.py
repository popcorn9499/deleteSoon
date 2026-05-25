from typing import Callable, Union

import config
from libs.networking.Logging import Logging
import socket
from socket import socket as socket_type
import sys
import select
import libs.networking.SendMessage as SendMessage

MESSAGE_TERMINATOR = "\n"
MESSAGE_TERMINATOR_BYTES = MESSAGE_TERMINATOR.encode("utf-8")

READ_BUFFER: int = 8192


class Listener:
    def __init__(self, tick_time: int):
        # listening sockets
        self.readSockets: list[socket_type] = []
        # writing sockets to be used only when ready to write some data
        self.writeSockets: list[socket_type] = []
        # clients/connections for the select statement to look at
        self.myClients: list[socket_type] = []
        # defined to put an udp connection to send messages to other socks with
        self.udpConnection: socket_type = Listener._create_udp()
        self.udpBroadcast: socket_type = Listener._create_udp_broadcast()

        # "ip:port": sock
        self.tcpConnections: dict[str, socket_type] = {}
        # "ip:port": sock
        self.udpConnections: dict[str, socket_type] = {}
        # this will be a dictionary filled with lists. keys will be "ip:port:sockType" : callback list
        self.callbackList: dict[str, list[Callable[[socket_type, tuple[str, int], str], None]]] = {}
        self.callbackConErrList: dict[str, list[Callable[[str], None]]] = {}
        self.tickCallback: list[Callable[[], None]] = []
        # list of SendMessage objects
        # str is ip:port:sockType
        self.writeMessages: dict[str, list[SendMessage.SendMessage]] = {}
        self.writeMessagesUDP: dict[socket_type, list[SendMessage.SendMessage]] = {}
        # rolling buffers for reading null terminated messages
        self.readBuffers: dict[socket_type, bytes] = {}
        self.logger: Logging = Logging(self, debug=True)
        self.externalIP: str = Listener._get_local_ip()

        self.tick_time: float = tick_time  # time in seconds
        self.done = False

    # weird code to get an ip
    @staticmethod
    def _get_local_ip_hack() -> str:
        s = socket_type(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # doesn't even have to be reachable
            s.connect(('192.255.255.255', 0))
            IP = s.getsockname()[0]
        except:
            IP = '127.0.0.1'
        finally:
            s.close()
        return IP

    @staticmethod
    def _get_local_ip() -> str:
        ip = socket.gethostbyname(socket.gethostname())
        if ip == "0.0.0.0" or ip.startswith("127"):
            print("regular ip obtaining method failed")
            ip = Listener._get_local_ip_hack()
        elif ip.startswith("192.168.1"):
            ip = config.vpn_tunnel_ip
        return ip

    def disable_logging(self) -> None:
        self.logger.debug = False

    # queues in messages to be written to the desired socket in the near future.
    # message as a SendMessage object
    # socket as a socket object
    # ip as a string
    # port as an int
    # ip and port being the socket we wish to send this message on
    # returns nothing
    def send_message_tcp(self, message: str, sock: Union[socket_type, None]) -> None:
        if sock.type == socket.SocketKind.SOCK_STREAM:
            if sock not in self.writeSockets:
                self.writeSockets.append(sock)
            sock_type = ""
            ip: str = ""
            port: int = -1
            # find the sock in the list gather the details  we want
            for key, conn in self.tcpConnections.items():
                if conn == sock:
                    key_split = key.split(":")
                    ip: str = key_split[0]
                    port: int = int(key_split[1])
                sock_type = sock.type
            # get our index and message and append it to our "queue"/dict array
            index = "{0}:{1}".format(self._gen_ip_str(ip, port), sock_type)
            send_message = SendMessage.SendMessage(ip, port, sock, message + MESSAGE_TERMINATOR)
            if index not in self.writeMessages:
                self.writeMessages.update({index: []})
            self.writeMessages[index].append(send_message)
        else:
            raise Exception("someone sent a udp socket as tcp")

        # queues in messages to be written to the desired socket in the near future.
        # message as a SendMessage object
        # socket as a socket object
        # ip as a string
        # port as an int
        # ip and port being the socket we wish to send this message on
        # returns nothing

    def send_message_udp(self, message: str, sock: Union[socket_type, None], ip: str, port: int) -> None:
        if sock.type == socket.SocketKind.SOCK_DGRAM:
            if sock not in self.writeSockets:
                self.writeSockets.append(sock)
            # find the sock in the list gather the details  we want
            send_message: SendMessage.SendMessage = SendMessage.SendMessage(ip, port, sock, message)
            if sock not in self.writeMessagesUDP:
                self.writeMessagesUDP.update({sock: []})
            self.writeMessagesUDP[sock].append(send_message)
        else:
            raise Exception("someone sent a tcp socket as UDP")

    def send_broadcast_udp(self, message: str, port: int) -> None:
        sock: socket_type = self.udpBroadcast
        ip: str = "<broadcast>"
        if sock not in self.writeSockets:
            self.writeSockets.append(sock)
        # find the sock in the list gather the details  we want
        send_message: SendMessage.SendMessage = SendMessage.SendMessage(ip, port, sock, message)
        if sock not in self.writeMessagesUDP:
            self.writeMessagesUDP[sock] = []

        self.writeMessagesUDP[sock].append(send_message)

    # creates a socket connect bound to a specific port.ip on the machine.
    # stores it in the appropriate socket lists. readSockets and writeSockets.
    # ip as string
    # port as an int
    # Returns nothing
    def add_tcp_socket(self, ip: str, port: int) -> socket_type:  # change this name
        try:
            sock: socket_type = socket_type(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.setblocking(False)
            sock.bind((ip, port))
            sock.listen()
            self.readSockets.append(sock)  # add our socket to the appropriate lists
            self.tcpConnections.update({self._gen_ip_str(ip, port): sock})
            return sock
        # port likely already in use
        except OSError as e:
            self.logger.debug = True
            self.logger.print("AN ERROR HAS OCCURRED BATTEN THE HATCHES A STORM IS COMING!")
            self.logger.print("Failed to bind {0}:{1} closing".format(ip, port))
            print("Error adding TCP socket", e)
            sys.exit(0)

    def add_udp_socket(self, ip: str, port: int) -> socket_type:
        try:
            sock: socket_type = socket_type(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.setblocking(False)
            sock.bind((ip, port))
            self.readSockets.append(sock)
            self.udpConnections.update({self._gen_ip_str(ip, port): sock})
            return sock
        # port likely already in use
        except OSError as e:
            self.logger.print("Failed to bind {0}:{1} closing".format(ip, port))
            print("Error adding UDP socket", e)
            sys.exit(0)

    '''
    add a connection to another machine's socket. stores it in the myClients list to be managed by our select statement
    ip as a string
    port as a int
    '''

    def add_tcp_connection(self, ip: str, port: int) -> Union[None, socket_type]:
        s: Union[None, socket_type] = None
        try:
            s = socket_type(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((ip, port))
            s.setblocking(False)
            self.myClients.append(s)
            index: str = self._gen_ip_str(ip, port)
            if index not in self.tcpConnections:
                self.tcpConnections.update({index: s})
            else:
                s.close()
                s = None
        # designed to give our program notice of a connection error to decide what to do in the future.
        except ConnectionRefusedError as e:
            print("Error adding TCP connection", e)
            self.error_con_callbacks(ip, port, socket.SocketKind.SOCK_STREAM)
            s = None
        except TimeoutError as e:
            print("Error adding TCP connection", e)
            self.error_con_callbacks(ip, port, socket.SocketKind.SOCK_STREAM)
            s = None
        except InterruptedError as e:
            print("Error adding TCP connection", e)
            self.error_con_callbacks(ip, port, socket.SocketKind.SOCK_STREAM)
            s = None
        return s

    @staticmethod
    def _create_udp():
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client_socket.bind((socket.gethostname(), 0))
        client_socket.setblocking(False)
        return client_socket

    @staticmethod
    def _create_udp_broadcast():
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        client_socket.setblocking(False)
        return client_socket

    # remove a connection properly
    # sock as a socket object
    # returns whether it was removed properly as a boolean
    def remove_connection(self, sock: socket_type) -> bool:
        removed: bool = False
        sock_key: str = ""
        real_sock_inf: Union[socket_type, None] = None
        try:
            '''
            another way to handle this would be to just look at the read and write sockets lists to 
            determine if its a connection or bound socket.
            '''
            if sock.type == socket.SocketKind.SOCK_STREAM:
                # find socket in connections ensuring its in our connection list.
                for key, conn in self.tcpConnections.items():
                    if conn == sock:
                        real_sock_inf = conn
                        sock_key = key
            elif sock.type == socket.SocketKind.SOCK_DGRAM:
                for key, conn in self.udpConnections.items():
                    if conn == sock:
                        real_sock_inf = conn
                        sock_key = key
            '''
            handle if the socket was never found in the conn list. Probably shouldn't be closed then
            '''
            if real_sock_inf:
                self.logger.print("Removing connection")
                # peer addr
                addr: str = "{0}:{1}".format(sock_key, real_sock_inf.type)
                if addr in self.callbackConErrList:  # call any callbacks
                    for callback in self.callbackConErrList[addr]:
                        callback(addr)
                # sock addr
                sockaddr_ip = sock.getsockname()[0]
                sockaddr_port = sock.getsockname()[1]
                sockaddr_key: str = "{0}:{1}".format(self._gen_ip_str(sockaddr_ip, int(sockaddr_port)), real_sock_inf.type)
                if sockaddr_key in self.callbackConErrList:  # call any callbacks
                    for callback in self.callbackConErrList[sockaddr_key]:
                        callback(addr)

                # Remove the received message buffer if it exists
                if sock in self.readBuffers:
                    del self.readBuffers[sock]

                # put any error-able calls towards the bottom. Ensures callbacks get called
                sock.close()
                if sock.type == socket.SocketKind.SOCK_STREAM:
                    del self.tcpConnections[sock_key]
                elif sock.type == socket.SocketKind.SOCK_DGRAM:
                    del self.udpConnections[sock_key]
                removed = True
                # if we get this far it's time to remove the proper socket
                if sock in self.readSockets:
                    self.readSockets.remove(sock)
                elif sock in self.writeSockets:
                    self.writeSockets.remove(sock)
                elif sock in self.myClients:
                    self.myClients.remove(sock)
        except OSError as e:
            # this will not really bother us as the socket was likely already closed, and we can just forget about it
            print("Error removing connection", e)
        return removed
        # maybe add callbacks so the appropriate tools can recreate connections

    # add a callback to happen each time we finish our read/write to and from sockets
    # takes in a function pointer as a callback
    # returns nothing
    def add_tick_callback(self, callback) -> None:
        self.tickCallback.append(callback)

    # remove a callback to happen each time we finish our read/write to and from sockets
    # takes in a function pointer as a callback
    # returns nothing
    def remove_tick_callback(self, callback) -> None:
        if callback in self.tickCallback:
            self.tickCallback.remove(callback)

    # add a callback for a specific ip/port combination
    # take in ip as a string
    # port as an int
    # callback as a function pointer
    def add_callback_tcp(self, ip: str, port: int, callback) -> None:  # note for future me add a throw exception error
        ip = self.convert_localhost(ip)
        addr: str = "{0}:{1}".format(self._gen_ip_str(ip, port), socket.SocketKind.SOCK_STREAM)
        if addr in self.callbackList:
            self.callbackList[addr].append(callback)
        else:
            self.callbackList.update({addr: [callback]})

    # add a callback for a specific ip/port combination
    # take in ip as a string
    # port as an int
    # callback as a function pointer
    # note that port 0 and ip "" would be the socket we might recv something for receiving from another host
    def add_callback_udp(self, ip: str, port: int, callback) -> None:  # note for future me add a throw exception error
        ip = self.convert_localhost(ip)
        addr: str = "{0}:{1}".format(self._gen_ip_str(ip, port), socket.SocketKind.SOCK_DGRAM)
        if addr in self.callbackList:
            self.callbackList[addr].append(callback)
        else:
            self.callbackList.update({addr: [callback]})

    # remove a callback for a specific ip/port combination
    # take in ip as a string
    # port as an int
    # callback as a function pointer
    def remove_callback_tcp(self, ip: str, port: int, callback) -> None:
        ip = self.convert_localhost(ip)
        addr: str = "{0}:{1}".format(self._gen_ip_str(ip, port), socket.SocketKind.SOCK_STREAM)
        if addr in self.callbackList and callback in self.callbackList[addr]:
            self.callbackList[addr].remove(callback)

    # remove a callback for a specific ip/port combination
    # take in ip as a string
    # port as an int
    # callback as a function pointer
    def remove_callback_udp(self, ip: str, port: int, callback) -> None:
        ip = self.convert_localhost(ip)
        addr: str = "{0}:{1}".format(self._gen_ip_str(ip, port), socket.SocketKind.SOCK_DGRAM)
        if addr in self.callbackList and callback in self.callbackList[addr]:
            self.callbackList[addr].remove(callback)

    # add a callback for connection errors for a specific ip/port combination
    # take in ip as a string
    # port as an int
    # callback as a function pointer
    def add_callback_con_error(self, ip: str, sock_type: socket.SocketKind, port: int, callback) -> None:
        ip = self.convert_localhost(ip)
        addr: str = "{0}:{1}".format(self._gen_ip_str(ip, port), sock_type)
        if addr in self.callbackConErrList:
            self.callbackConErrList[addr].append(callback)
        else:
            self.callbackConErrList.update({addr: [callback]})

    def remove_callback_con_error(self, ip: str, sock_type: socket.SocketKind, port: int, callback):
        ip = self.convert_localhost(ip)
        addr: str = "{0}:{1}".format(self._gen_ip_str(ip, port), sock_type)
        if addr in self.callbackConErrList and callback in self.callbackConErrList[addr]:
            self.callbackConErrList[addr].remove(callback)

    # try to call any callbacks on a specific ip/port combination
    # ip as a string
    # port as an int
    def error_con_callbacks(self, ip: str, port: int, sock_type: socket.SocketKind) -> None:
        ip: str = "{0}:{1}".format(self._gen_ip_str(ip, port), sock_type)
        if ip in self.callbackConErrList:  # call any callbacks
            for callback in self.callbackConErrList[ip]:
                callback(ip)

    # if the ip is localhost it converts it to the numbers 127.0.0.1
    # takes in a string as ip
    # returns a string
    def convert_localhost(self, ip: str) -> str:
        if ip == "localhost" or ip == "0.0.0.0" or ip == self.externalIP:
            ip = "127.0.0.1"
        return ip

    # returns if the ip and port link to a socket.
    # takes in a string as ip
    # port as int
    # returns a boolean
    def is_socket(self, ip: str, port: int) -> bool:
        reads: bool = self._is_socket(self.readSockets, ip, port)
        writes: bool = self._is_socket(self.writeSockets, ip, port)
        return reads or writes

    # returns if an ip/port is in a specific socket list
    # takes in
    # socketList as a list of sockets
    # ip as a string
    # port as an int
    # returns a boolean
    def _is_socket(self, socket_list: list[socket_type], ip: str, port: int) -> bool:
        address = tuple((ip, port))
        result: bool = False
        sock = None
        try:
            for sock in socket_list:
                sock_addr: str = sock.getsockname()
                if sock_addr[0] == address[0] and sock_addr[1] == address[1]:
                    result = True
        except OSError as e:
            print("Error checking if we have a socket", e)
            if sock:
                self.remove_connection(sock)
        return result

        # generates a string of the ip:port

    # this is used for encoding port/ips into dictionaries
    # ip as string
    # port as an int
    # returns a string
    def _gen_ip_str(self, ip: str, port: int) -> str:
        ip = self.convert_localhost(ip)
        return "{0}:{1}".format(ip, port)

    # Reads a message from a socket and creates a callback for it to the desired functions. as specified
    # eachSocket is a socket
    # ip as a string
    # port as int
    # returns nothing
    def read_msg(self, each_socket: socket_type, ip: str, port: int) -> None:
        recv_addr: tuple[str, int] = (each_socket.getpeername()[0], each_socket.getpeername()[1])
        new_data: Union[int, bytes] = 1
        try:

            new_data = each_socket.recv(READ_BUFFER)

            datastr: str = new_data.decode('utf-8')  # be a string
            # call all callbacks for that specific ip and port
            for callback in self.callbackList["{0}:{1}".format(self._gen_ip_str(ip, port), each_socket.type)]:
                callback(each_socket, recv_addr, datastr)  # call a function that was added to our callback list
 
        except socket.timeout as e:
            print("Socket timeout reading message", e)
        except BlockingIOError:
            # We intentionally read until the buffer is exhausted
            pass
        self.logger.print("done reading")

        # if each_socket in self.readBuffers and new_data != b'':
        #     # While there are complete messages in the buffer, send em off
        #     while each_socket in self.readBuffers and MESSAGE_TERMINATOR_BYTES in self.readBuffers[each_socket]:
        #         # Pull out a complete message from the buffer, removing once finished
        #         null_index = self.readBuffers[each_socket].find(MESSAGE_TERMINATOR_BYTES)
        #         data = self.readBuffers[each_socket][:null_index]
        #         self.readBuffers[each_socket] = self.readBuffers[each_socket][null_index + 1:]

        #         datastr: str = data.decode('utf-8')  # be a string
        #         # call all callbacks for that specific ip and port
        #         for callback in self.callbackList["{0}:{1}".format(self._gen_ip_str(ip, port), each_socket.type)]:
        #             callback(each_socket, recv_addr, datastr)  # call a function that was added to our callback list
        # else:  # remove the connection if they're sending empty string
        #     self.remove_connection(each_socket)

            # checks if the port and ip make up an udp connection

    # takes in a list of sockets and closing them all.
    @staticmethod
    def _close_socks_in_list(socks: list[socket_type]) -> None:
        for conn in socks:
            try:
                conn.close()
            # this should never happen but I experienced it.
            except OSError as e:
                print("Error closing a socket", e)

    def start_listening(self) -> None:
        each_socket = None
        while not self.done:
            try:
                for sock in (self.readSockets + self.myClients + self.writeSockets):
                    # Remove file descriptor if closed
                    if sock.fileno() < 0:
                        print("Bad file descriptor")
                        self.remove_connection(sock)
                        if sock in self.writeSockets:
                            self.writeSockets.remove(sock)
                        if sock in self.readSockets:
                            self.readSockets.remove(sock)
                        if sock in self.myClients:
                            self.myClients.remove(sock)

                readable, writeable, exceptions = select.select(
                    self.readSockets + self.myClients,
                    self.writeSockets,
                    self.readSockets,
                    self.tick_time
                )

                for callback in self.tickCallback:  # handle external tasks to the loops
                    callback()

                exceptionHappened = False
                for problem in exceptions:
                    # ... probably a client socket
                    self.remove_connection(problem)
                    exceptionHappened = True
                if exceptionHappened:
                    continue
                
                moreWrite = False

                # ensure this is above my reading so that we never fill this queue up massively
                for each_socket in writeable:
                    if each_socket.type == socket.SocketKind.SOCK_STREAM:
                        addr = None
                        for key, conn in self.tcpConnections.items():
                            if conn == each_socket:
                                addr = "{0}:{1}".format(key, conn.type)
                        if addr in self.writeMessages:
                            msg = self.writeMessages[addr][0]
                            bytes_to_send = min(len(msg.encoded_msg) - msg.sent_bytes, 4096)
                            each_socket.send(msg.encoded_msg[msg.sent_bytes:msg.sent_bytes + bytes_to_send])
                            msg.sent_bytes += bytes_to_send

                            if msg.sent_bytes == len(msg.encoded_msg):
                                # We've sent the entire message, we can remove it
                                self.writeMessages[addr].remove(msg)

                            if len(self.writeMessages[addr]) < 1:
                                # We've sent all messages for this socket, it is no longer one we want to write to
                                del self.writeMessages[addr]
                                self.writeSockets.remove(each_socket)
                    elif each_socket.type == socket.SocketKind.SOCK_DGRAM:
                        if each_socket in self.writeMessagesUDP:
                            message = self.writeMessagesUDP[each_socket].pop(0)
                            # if we cannot send a message we forget about it
                            try:
                                each_socket.sendto(message.message.encode('utf-8'), (message.ip, message.port))
                            except socket.error:
                                pass
                            if len(self.writeMessagesUDP[each_socket]) < 1:
                                del self.writeMessagesUDP[each_socket]
                                self.writeSockets.remove(each_socket)
                            else:
                                moreWrite = True
                                
                # ensure we jump back to do more writing if we need before we read another message
                if moreWrite:
                    continue

                for each_socket in readable:
                    # do not feel like touching this right now
                    if each_socket.type == socket.SocketKind.SOCK_STREAM:
                        ip = each_socket.getsockname()[0]
                        port = each_socket.getsockname()[1]
                        is_accepted = self._is_socket(self.myClients, ip, port)
                        is_accepted_peer = False
                        try:
                            ip_peer = each_socket.getpeername()[0]
                            port_peer = each_socket.getpeername()[1]
                            is_accepted_peer = self._is_socket(self.myClients, ip_peer, port_peer)
                        except OSError as e:
                            print("Error getting socket peername", e)
                        # check the listening sockets to see if its any of them in tcp anyways
                        if each_socket in self.readSockets:
                            # new client
                            conn, addr = each_socket.accept()
                            conn.setblocking(False)  # ensure this socket is non-blocking
                            self.logger.print('Connected by {0}'.format(addr))
                            self.myClients.append(conn)
                            self.tcpConnections.update({self._gen_ip_str(conn.getpeername()[0], conn.getpeername()[1]):
                                                        conn})
                            # ... read handled by select, and ... later
                        elif is_accepted or is_accepted_peer:  # handle checking if we wish to read this or not.
                            if "{0}:{1}".format(self._gen_ip_str(self.convert_localhost(ip), port),
                                                each_socket.type) in self.callbackList:
                                self.read_msg(each_socket, ip, port)
                            elif "{0}:{1}".format(
                                    self._gen_ip_str(self.convert_localhost(each_socket.getpeername()[0]),
                                                         each_socket.type),
                                    each_socket.getpeername()[1]) in self.callbackList:
                                ip = each_socket.getpeername()[0]
                                port = each_socket.getpeername()[1]
                                self.read_msg(each_socket, ip, port)
                            elif "{0}:{1}".format(
                                    self._gen_ip_str(self.convert_localhost(each_socket.getpeername()[0]),
                                                         each_socket.getpeername()[1]),
                                    each_socket.type) in self.callbackList:
                                ip = each_socket.getpeername()[0]
                                port = each_socket.getpeername()[1]
                                self.read_msg(each_socket, ip, port)
                            elif "{0}:{1}".format(self._gen_ip_str("", port), each_socket.type) in \
                                    self.callbackList:
                                self.read_msg(each_socket, ip, port)
                            elif "{0}:{1}".format(self._gen_ip_str(self.convert_localhost(""),
                                                                       each_socket.getpeername()[1]),
                                                  each_socket.type) in self.callbackList:
                                ip = each_socket.getpeername()[0]
                                port = each_socket.getpeername()[1]
                                self.read_msg(each_socket, ip, port)
                            else:
                                self.remove_connection(each_socket)
                        else:
                            self.remove_connection(each_socket)
                    elif each_socket.type == socket.SocketKind.SOCK_DGRAM:
                        data, addr = each_socket.recvfrom(READ_BUFFER)
                        sock_address: str = "{0}:{1}"
                        if each_socket == self.udpConnection:
                            # todo look into potentially changing this
                            sock_address = sock_address.format(":0", each_socket.type)
                        # todo note this code may never actually happen. for listening to broadcast use :0
                        elif each_socket == self.udpBroadcast:
                            sock_address = sock_address.format("<broadcast>:0", each_socket.type)
                        else:
                            for key, conn in self.udpConnections.items():
                                if conn == each_socket:
                                    sock_address = sock_address.format(key, each_socket.type)

                        if sock_address in self.callbackList:
                            for callback in self.callbackList[sock_address]:
                                # call a function that was added to our callback list
                                callback(each_socket, addr, data.decode("utf-8"))

                

                

            except socket.timeout as e:
                print("Socket timeout in socket loop", e)
            except socket.error as e:
                print("Generic socket error in socket loop", e)
                if each_socket:  # remove sock if it exists since it likely caused the error
                    self.remove_connection(each_socket)
            except KeyboardInterrupt:
                self.logger.print("RIP")
                self.logger.print("Closing Connections please wait!")
                # close all clients
                self._close_socks_in_list(self.myClients)
                self._close_socks_in_list(self.readSockets)
                self._close_socks_in_list(self.writeSockets)
                self.done = True
            except UnicodeDecodeError as e:  # handle unicode decode errors
                print("Unicode decode error in socket loop", e)
            # removed as we don't care if the program crashes right now
            # except Exception:
            #     # if (not self.removeConnection(eachSocket)):
            #     #   self.errorConCallbacks(ip,port)
            #     exc_type, exc_obj, exc_tb = sys.exc_info()
            #     filename = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            #     self.logger.print("{0} {1} {2}".format(exc_type, filename, exc_tb.tb_lineno))
