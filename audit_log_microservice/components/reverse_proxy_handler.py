from components.base_service import BaseService
from components.decorators import get


class ReverseProxyHandler(BaseService):
    @get
    def process_request(self,):
        """ Method to implement a simple round-robin alg for load balancing amongst all ports in service registry. """
        if self.rate_limit():
            return self.error_429()
        if self.path.replace('/', '') != 'service-discovery':
            return self.return_response_payload(status=404, message='Resource Not Found')
        self.server.service_registry_mutex.acquire()
        # assign nodes in sequence. if len of service registry reached start over from 0.
        service_registry_len = len(self.server.service_registry)
        if service_registry_len != 0:
            if self.server.service_index < (service_registry_len - 1):
                self.server.service_index += 1
            else:
                self.server.service_index = 0
            for i, port_num in enumerate(self.server.service_registry):
                if i == self.server.service_index:
                    port = port_num
                    break

            service = f'http://0.0.0.0:{port}'

        else:
            service = 'No active instances of service.'
        self.server.service_registry_mutex.release()
        response = {
            'server_ip': service,
        }

        return self.return_response_payload(raw_result=response, status=200, message='Success')

    def safety(self,) -> None:
        return self.process_request()
