import json
import socket
from threading import Timer, Lock, Thread
from socketserver import ThreadingMixIn
from http.server import BaseHTTPRequestHandler, HTTPServer
from components.helpers import INTERNAL_AUTH_TOKEN, LOCAL_HOST, GROUP_PORT, BUFFER_SIZE, group_socket
from components.cache import EventTypesCache, ClientsCache

# Init and bind socket for service discovery mechanism.


class Server(ThreadingMixIn, HTTPServer):
    def __init__(self, host: str, port: int, request_handler: BaseHTTPRequestHandler, name: str, server_type: str) -> None:
        self.name = name
        self.HOST = host
        self.PORT = port
        self.server_type = server_type
        self.clients_cache = ClientsCache(values={})
        self.clients_cache_mutex = Lock()
        super().__init__((host, port), request_handler)

    def listen_for_heart_beat(self, node_type: str):
        """ Method to listen for intermittent udp packets sent to multicast group. """
        message, addr = group_socket.recvfrom(BUFFER_SIZE)
        if self.server_type == 'api_server':
            # Microservice server send port number to group if message matches internal auth token when message recieved.
            if message.decode('utf-8') == f'\"{INTERNAL_AUTH_TOKEN}\"':
                port_num = str.encode(
                    f'{self.PORT}:{INTERNAL_AUTH_TOKEN}')
                group_socket.sendto(port_num, addr)
        elif self.server_type == 'reverse_proxy':
            # Add new port number to service registry.
            message = message.decode('utf-8')
            if message == f'\"{INTERNAL_AUTH_TOKEN}\"':
                Timer(
                    interval=.5,
                    function=self.listen_for_heart_beat,
                    args=(self.server_type,),
                ).start()
                return
            message = message.split(':')[0]
            if message not in self.service_registry:
                self.service_registry_mutex.acquire()
                # service_registry is a dict with port number of available service and number of heartbeats with no response
                # every time a hearbeat is not responded to this value is updated
                # if no replies is greater than 3 remove service from registry
                self.service_registry[message] = 0
                for port in self.service_registry:
                    if port != message:
                        self.service_registry[port] += 1
                        if self.service_registry[port] > 3:
                            del self.service_registry[port]
                self.service_registry_mutex.release()
        Timer(
            interval=.5,
            function=self.listen_for_heart_beat,
            args=(self.server_type,),
        ).start()

    def heartbeat_multicast(self,) -> None:
        """
        Service discovery method.
        Sends UDP multicast packets intermittently to find active service instances.
        To Do:
            -> This approach works only if the service nodes share a network.
            -> In future implement TLS/SLL to allow secure transmission to nodes running on a separate network.
        """
        ping_message = json.dumps(f'{INTERNAL_AUTH_TOKEN}').encode('utf-8')
        group_socket.sendto(ping_message, (LOCAL_HOST, GROUP_PORT))
        Timer(interval=0.5, function=self.heartbeat_multicast,).start()

    def bind(self) -> None:
        """ Abstract methood for binding to host:port pair. Child classes are free to do any init needed before binding."""
        ...


class GatewayServer(Server):
    """ Class representing a gateway server to service. """

    def __init__(self, host: str, port: int, request_handler: BaseHTTPRequestHandler, name: str, server_type: str) -> None:
        self.service_registry = {}
        self.service_index = 0
        self.service_registry_mutex = Lock()
        super().__init__(host, port, request_handler, name, server_type)

    def bind(self) -> None:
        """ Method to init heart beat multicast and listening for gateway service and bind to host:port."""
        self.heartbeat_multicast()
        Thread(
            target=self.listen_for_heart_beat,
            args=(self.server_type,),
        ).start()
        super().serve_forever()


class MicroServiceServer(Server):
    def __init__(self, host: str, port: int, request_handler: BaseHTTPRequestHandler, name: str, server_type: str) -> None:
        self.event_types_cache = EventTypesCache(values={})
        self.event_types_cache_mutex = Lock()
        super().__init__(host, port, request_handler, name, server_type)

    def bind(self) -> None:
        """ Method to init heart beat listening for api microservice and bind to host:port."""
        Thread(
            target=self.listen_for_heart_beat,
            args=(self.server_type,),
        ).start()
        super().serve_forever()
