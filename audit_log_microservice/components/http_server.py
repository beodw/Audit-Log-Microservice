from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from socketserver import ThreadingMixIn
from threading import Timer, Lock
import socket
from dotenv import dotenv_values

LOCAL_ENV = dotenv_values(".env")
INTERNAL_AUTH_TOKEN = LOCAL_ENV['INTERNAL_AUTH_TOKEN']

# Resources to manage service discovery within cluster.
LOCAL_HOST = '127.0.0.1'
GROUP_PORT = 5007
MULTICAST_TTL = 255
BUFFER_SIZE = 1024

group_socket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)
group_socket.bind((LOCAL_HOST, GROUP_PORT))

# Resources to manage service registry

# index of service to be returned to client
service_index = 0

# mutex to prevent race conditions
service_registry_mutex = Lock()

# list of services as port numbers. in practice these woulc be subdomains.
service_registry = {}


class ThreadingSimpleServer(ThreadingMixIn, HTTPServer):
    ...


class Server:
    def __init__(self, host: str, port: int, request_handler: BaseHTTPRequestHandler, name: str, server_type: str) -> None:
        self.name = name
        self.HOST = host
        self.PORT = port
        self.request_handler = request_handler
        self.server_type = server_type

    def listen_for_heart_beat(self, node_type: str):
        message, addr = group_socket.recvfrom(BUFFER_SIZE)
        if self.server_type == 'api_server':
            # Microservice server send port number to group if message matches internal auth token when message recieved.
            if message.decode() == f'\"{INTERNAL_AUTH_TOKEN}\"':
                port_num = str.encode(
                    f'{self.PORT}:{INTERNAL_AUTH_TOKEN}')
                group_socket.sendto(port_num, addr)
        elif self.server_type == 'reverse_proxy':
            # Add new port number to service registry.
            message = message.decode()
            if message == f'\"{INTERNAL_AUTH_TOKEN}\"':
                Timer(
                    interval=1,
                    function=self.listen_for_heart_beat,
                    args=(self.server_type,),
                ).start()
                return
            message = message.split(':')[0]
            if message not in service_registry:
                service_registry_mutex.acquire()

                # service_registry is a dict with port number of available service and number of heartbeats with no response
                # every time a hearbeat is not responded to this value is updated
                # if no replies is greateer than 3 remove service from registry
                service_registry[message] = 0
                for port in service_registry:
                    if port != message:
                        service_registry[port] += 1
                        if service_registry[port] > 3:
                            del service_registry[port]
                service_registry_mutex.release()
        Timer(
            interval=1,
            function=self.listen_for_heart_beat,
            args=(self.server_type,),
        ).start()

    def heartbeat_multicast(self,) -> None:
        """
        Service discovery function.
        Sends UDP multicast packets intermittent to find active service instances.
        Updates active services list. In real world implement a publish subscribe system to propagate list to all gateway instances.
        """
        ping_message = json.dumps(f'{INTERNAL_AUTH_TOKEN}').encode('utf-8')
        group_socket.sendto(ping_message, (LOCAL_HOST, GROUP_PORT))
        Timer(interval=0.5, function=self.heartbeat_multicast,).start()

    def bind(self) -> None:
        ...


class GatewayServer(Server):
    def __init__(self, host: str, port: int, request_handler: BaseHTTPRequestHandler, name: str, server_type: str) -> None:
        self.service_registry = []
        super().__init__(host, port, request_handler, name, server_type)

    def bind(self) -> None:
        self.heartbeat_multicast()
        self.listen_for_heart_beat(self.server_type)
        ThreadingSimpleServer((self.HOST, self.PORT),
                              self.request_handler).serve_forever()


class MicroServiceServer(Server):
    def bind(self) -> None:
        self.listen_for_heart_beat(self.server_type)
        ThreadingSimpleServer((self.HOST, self.PORT),
                              self.request_handler).serve_forever()
