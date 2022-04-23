from components.base_service import BaseService
from components.helpers import HOST
from components import http_server

"""
This module defines the handler for the gateway to the service.
It keeps a registry of available service instances and returns one at random to client. 
"""


class ReverseProxyHandler(BaseService):
    def process_request(self,):
        """ Reverse proxy logic. Implements a simple round-robin alg for load balancing amongst all ports in service registry list. """
        print(f'{self.server} processing request')
        if self.rate_limit():
            return self.error_429()
        service_registry_mutex, service_registry, service_index = http_server.service_registry_mutex, http_server.service_registry, http_server.service_index
        service_registry_mutex.acquire()
        # assign nodes in sequence. if len of service registry reached start over from 0.
        if service_index < (len(service_registry) - 1):
            service_index += 1
        else:
            service_index = 0
        for i, port_num in enumerate(service_registry):
            if i == service_index:
                port = port_num
                break
        http_server.service_index = service_index
        service_registry_mutex.release()
        if self.path.replace('/', '') != 'service-discovery':
            return self.return_response_payload(status=404, message='Resource Not Found')
        response = {
            'server_ip': f'http://localhost:{port}',
        }
        return self.return_response_payload(raw_result=response, status=200, message='Success')

    def safety(self,) -> None:
        return self.process_request()
