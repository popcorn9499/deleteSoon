class Logging:
    def __init__(self, listener, port=None, ip="127.0.0.1", debug=False, new_line="\r\n"):
        self.listener = listener
        self.port = port
        self.ip = ip
        self.debug = debug
        self.port = port
        self.newLine = new_line
        if port:
            self.listener.add_udp_sock(ip, port)

    def print(self, msg):
        if self.debug:
            print(msg, end=self.newLine)
        if self.port:
            self.listener.send_message("{0}{1}".format(msg, self.newLine), ip=self.ip, port=self.port)
