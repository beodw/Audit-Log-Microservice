from components.errors import log
from http.server import BaseHTTPRequestHandler
import json
import socketserver
from typing import Dict, List, Tuple, Any
from urllib.parse import unquote, unquote_plus
from components.decorators import authenticate


class BaseService(BaseHTTPRequestHandler):
    """ Base class to implement logic of application. Both gateway and micro-service instances inherit from this class. """

    def __init__(self, request: bytes, client_address: Tuple[str, int], server: socketserver.BaseServer) -> None:
        self.pay_load = {}  # instance variable to hold request details.
        super().__init__(request, client_address, server)

    def log_message(self, format: str, *args: Any) -> None:
        """ Override log message method to prevent terminal from cluttering with logs. """
        ...

    def rate_limit(self,) -> bool:
        """
        Method to help mitigate DDoS attack.
        Limits requests to 1 per seconds.
        """
        # find client last request in cache if not found then add client request to cache
        # if found then check if request was less than 1 second ago. if true rate limit client.
        self.server.clients_cache_mutex.acquire()
        client_exists = self.server.clients_cache.does_client_exist(
            client_ip=self.client_address[0],
        )
        if not client_exists:
            self.server.clients_cache.add_client(
                client_ip=self.client_address[0])
            self.server.clients_cache_mutex.release()
            return False
        else:
            limit_rate = self.server.clients_cache.check_request_rate(
                client_ip=self.client_address[0],
            )
            self.server.clients_cache.add_client(
                client_ip=self.client_address[0])
            self.server.clients_cache_mutex.release()
            return limit_rate

    def process_request(self):
        """ Abstract method to process request. Must be defined by subclasses."""
        ...

    def return_response_payload(self, raw_result: List[dict] = [], status: int = 200, message: str = '') -> dict:
        """ Method for parsing list of dict into utf-8 encoded bytes containing data as json. """
        if message != '':
            raw_result = {
                'status': message,
                'payload': raw_result,
            }
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        return self.wfile.write(
            bytes(
                json.dumps(raw_result),
                "utf-8",
            )
        )

    def parse_url_encoding_to_dict(self, req_body: str) -> Dict[str, str or List]:
        """
        Method to populate pay_load dict by:
        1. parsing url encoded string into normal string using funcs from urllib.parse.
        2. Exctracting key value pairs from this string.
        """
        # 'param1=foo&param1=bar' -> ['param1=foo', 'param2=bar']
        req_body = req_body.split("&")
        for key_val_string in req_body:
            # 'param1=foo' -> ['param1', 'foo']
            string = key_val_string.split('=')
            # Parse urlencoding e.g. 'hello%20world' -> 'hello world'
            string = [unquote_plus(unquote(string)) for string in string]
            # if not already in pay_load dict add as key, val pair
            if not string[0] in self.pay_load:
                self.pay_load[string[0]] = string[1]
            # else if already in pay_load dict chain into list {param1 : [val1, val2, ...]}
            else:
                self.pay_load[string[0]] = [*self.pay_load[string[0]], string[1]] if isinstance(
                    self.pay_load[string[0]], list) else [self.pay_load[string[0]], string[1]]

    def read(self,) -> bool:
        """
        Method to read bytes recieved to from client. 
        Calls parse_url_encoding_to_dict to generate dict from request bytes.
        Returns True if successful else returns False
        """
        # get content length
        if not self.validate_content_type():
            return False
        try:
            # get content-length
            c_len = int(self.headers.get('Content-Length'))
            # decode bytes into str using content length
            req_body = self.rfile.read(c_len).decode('utf-8')
            # populate self.pay_load with values in request body.
            self.parse_url_encoding_to_dict(req_body)
            return True
        except Exception as e:
            return False

    def validate_content_type(self, accepted_content_types: List[str] = ['application/x-www-form-urlencoded']) -> Dict[str, str]:
        """ 
        Method to ensure that content-type header conforms to pre-defined content-types.
        Content-types is implemented as a list which can be updated to add more content-types.
        Returns true if content type in list and false otherwise.
        """
        return self.headers.get('Content-Type') in accepted_content_types

    def error_500(self) -> dict:
        """
        Convenience method to return http 500 response if internal server error occurs.
        """
        return self.return_response_payload(status=500, message="Internal Server Error. Please report to admin.")

    def error_429(self,):
        """
        Convenience method to return http 429 response for rate limiting.
        """
        return self.return_response_payload(status=429, message="Too many requests. Requests are limited to 1 per second.")

    def safety(self) -> dict:
        """
        Method to catch unforseen errors such as network errors or improperly formed requests. Wraps GET and POST requests.
        """
        try:
            if self.rate_limit():
                return self.error_429()
            if not self.read():
                return self.return_response_payload(status=400, message="Bad Request. Could not read payload. Ensure it is x-www-form-urlencoded.")
            return self.process_request()
        except Exception as e:
            log(e)
            return self.error_500()

    @authenticate
    def do_GET(self):
        """ 
        Required method inherited from BaseHTTPRequestHandler to handle get requests.
        Decorated with authenticate decorator from components.decorators.
        """
        return self.safety()

    @authenticate
    def do_POST(self):
        """
        Required method inherited from BaseHTTPRequestHandler to handle post requests.
        Decorated with authenticate decorator from components.decorators.
        """
        return self.safety()
