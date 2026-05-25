import os
import time
from datetime import datetime
from typing import Union, Callable

import config
from libs.networking.Listener import Listener
from Gossip import GossipManager
from socket import socket as socket_type


myResponse = """HTTP/1.1 {0}
Content-Length: {1}
Content-Type: {2}
"""

CONTENT_TYPE = {".html": "text/html", ".js": "text/javascript", ".css": "text/css",
                ".txt": "text/plain", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", "DEFAULT": "application/octet-stream", ".ico": "image/png"}

STATUS_CODES = {"400": "400 Bad Request", "200": "200 OK", "404": "404 Not Found", "403": "403 Forbidden",
                "401": "401 Unauthorized", "411": "411 Length Required", "418": "I'm a teapot", "500": "500 Internal Server Error"}

ROOT_PATH="webroot"
class WebExectutor:
    network: Listener
    gossip_manager: GossipManager
    def __init__(self, network: Listener, gossip_manager: GossipManager):
        self.network = network
        self.gossip_manager = gossip_manager
        # todo fix this so my networking code handles "" ips correctly
        self.network.add_callback_tcp("127.0.0.1", config.website_port, self.recv_msg)

    def recv_msg(self, sock: socket_type, addr, msg):

        #print('Connected by', addr)
       #print("[{0}] {1}".format(datetime.now(), msg))

        args = msg.split(" ")
        realBody = ""

        status = STATUS_CODES["400"]
        contentType = ""
        responseHeaders = ""
        if (len(args) > 2):
            path = args[1]
            print("Requesting {0}".format(path))
            if (path.find("../") != -1):
                status = STATUS_CODES["400"]
            if (args[
                0] == "GET"):  # we are a poor webserver we dont handle posting to a server side script or something.
                if (path == "/"):
                    path = "/index.html"
                responseData = self.getFile(path)
                status = responseData[0]
                responseHeaders += responseData[2]
                realBody = responseData[3]
                contentType = responseData[1]
                if path == "/index.html":
                    peers = ""
                    for node in self.gossip_manager.node_list:
                        peers += self.gossip_manager.node_list[node].to_html()
                    curr = time.time()
                    realBody = realBody.format(lie=config.lying*100, num_peers=config.num_peers, om_level=config.om_level,
                                               word_1=config.words[0],
                                               word_1_last_consensus=round(curr-config.words_last_consensus[0], 2),
                                               word_1_last_changed=round(curr-config.words_last_set[0], 2),
                                               word_2=config.words[1],
                                               word_2_last_consensus=round(curr-config.words_last_consensus[1], 2),
                                               word_2_last_changed=round(curr-config.words_last_set[1], 2),
                                               word_3=config.words[2],
                                               word_3_last_consensus=round(curr-config.words_last_consensus[2], 2),
                                               word_3_last_changed=round(curr-config.words_last_set[2], 2),
                                               word_4=config.words[3],
                                               word_4_last_consensus=round(curr-config.words_last_consensus[3], 2),
                                               word_4_last_changed=round(curr-config.words_last_set[3], 2),
                                               word_5=config.words[4],
                                               word_5_last_consensus=round(curr-config.words_last_consensus[4], 2),
                                               word_5_last_changed=round(curr-config.words_last_set[4], 2),
                                               peer_list=peers)
            # elif (args[0] == "POST"):
            #     status = responseData[0]
            #     responseHeaders += responseData[2]
            #     realBody = responseData[3]
            #     contentType = responseData[1]
            # elif (args[0] == "DELETE"):
            #     status = responseData[0]
            #     responseHeaders += responseData[2]
            #     realBody = responseData[3]
            #     contentType = responseData[1]
        else:
            status = STATUS_CODES["400"]

        #print("Response status {0}".format(status))
        if (responseHeaders != ""):  # remove the trailing third \n if our response headers is empty
            responseHeaders += "\n"
        realResponse = myResponse.format(status, len(realBody),
                                         contentType) + responseHeaders + "\n"  # add in the final space to seperate the header from body
        #print("Response Headers {0}".format(realResponse))
        self.network.send_message_tcp(realResponse + realBody, sock)
        #self.conn.sendall((realResponse).encode() + realBody)


    # returns (status,contentType,body)
    def getFile(self, path):
        fileExt = os.path.splitext(path)[1]
        if fileExt in CONTENT_TYPE:
            contentType = CONTENT_TYPE[fileExt]
        else:
            contentType = CONTENT_TYPE["DEFAULT"]
        fullPath = "./{0}/{2}".format(ROOT_PATH, os.sep, path)
        # add in handling to check file extension against list of content types
        if (os.path.isfile(fullPath)):
            if (contentType.find("text") > -1):  # read text
                f = open(fullPath, "rt")
                realBody = f.read()
                status = STATUS_CODES["200"]
                print("file exists")
                f.close()
            else:  # must be binary
                f = open(fullPath, "rb")
                realBody = f.read()
                status = STATUS_CODES["200"]
                f.close()
        else:
            status = STATUS_CODES["404"]
            realBody = ""
            # print("Fill not exist")

        headers = ""
        return (status, contentType, headers, realBody)