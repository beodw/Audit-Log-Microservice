from pydoc import cli
from components.errors import log
from http.server import BaseHTTPRequestHandler
import json
import socketserver
from typing import Dict, List, Tuple
from urllib.parse import unquote, unquote_plus
from components.decorators import authenticate
from components.cache import clients_cache, clients_cache_mutex


class BaseService(BaseHTTPRequestHandler):
    def __init__(self, request: bytes, client_address: Tuple[str, int], server: socketserver.BaseServer) -> None:
        self.pay_load = {}
        super().__init__(request, client_address, server)

    def rate_limit(self,) -> bool:
        # find client last request in cache if not found then add to cache
        # if found then check if request was less than 30 seconds ago. if true rate limit client.
        clients_cache_mutex.acquire()
        client_exists = clients_cache.does_client_exist(
            client_ip=self.client_address[0],
        )
        if not client_exists:
            clients_cache.add_client(client_ip=self.client_address[0])
            clients_cache_mutex.release()
            return False
        else:
            limit_rate = clients_cache.check_request_rate(
                client_ip=self.client_address[0],
            )
            clients_cache.add_client(client_ip=self.client_address[0])
            clients_cache_mutex.release()
            return limit_rate

    def process_request(self):
        ...

    def return_response_payload(self, raw_result: List[dict] = [], status: int = 200, message: str = '') -> dict:
        """ Method for parsing list of dict into utf-8 encoded bytes containing data as json """
        raw_result = {'status': message,
                      'payload': raw_result} if message != '' else raw_result
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        return self.wfile.write(bytes(json.dumps(raw_result), "utf-8"))

    # func to gen pay_load dict by parsing url endoded string into normal string using funcs from urllib.parse
    # e.g. "hello%20world" => "hello world"
    def parse_url_encoding_to_dict(self, string) -> Dict[str, str or List]:
        string: List[str] = string.split('=')
        string = [unquote_plus(unquote(string)) for string in string]
        # if not already in pay_load dict add as key, val pair
        if not string[0] in self.pay_load:
            self.pay_load[string[0]] = string[1]
        else:  # if already in pay_load dict chain into list [val1, val2,...]
            self.pay_load[string[0]] = [*self.pay_load[string[0]], string[1]] if not isinstance(
                self.pay_load[string[0]], str) else [self.pay_load[string[0]], string[1]]

    def read(self,) -> bool:
        # get content length
        if not self.validate_content_type():
            return False
        try:
            c_len = int(self.headers.get('Content-Length'))

            # decode bytes using content length
            req_body = self.rfile.read(c_len).decode(
                'utf-8')

            # get individual values sent in request body
            req_body = req_body.split("&")

            # create dict containing request body as (key, val) pairs and store in self.pay_load. if duplicate keys chain into a list e.g {...,fieldA: [val1, val2, ...]}
            for key_val_string in req_body:
                self.parse_url_encoding_to_dict(key_val_string)

            return True
        except Exception as e:
            return False

    def validate_content_type(self, accepted_content_types: List[str] = ['application/x-www-form-urlencoded']) -> Dict[str, str]:
        """ Implemented content-types as list so it can easily be updated to accept different content types. Returns true if valid content type false otherwise."""
        return False if self.headers.get(
            'Content-Type') not in accepted_content_types else True

    def error_500(self) -> dict:
        return self.return_response_payload(status=500, message="Internal Server Error. Please report to admin.")

    def error_429(self,):
        return self.return_response_payload(status=429, message="Too many requests. Requests are limited to 1 per second.")

    # catch any errors such as network errors or wrong request format.
    def safety(self) -> dict:
        try:
            if not self.read():
                return self.return_response_payload(status=400, message="Bad Request. Could not read payload. Ensure it is x-www-form-urlencoded.")
            return self.process_request()
        except Exception as e:  # in prod use distributed error logging?
            log(e)
            return self.error_500()

    @authenticate
    def do_GET(self):
        return self.safety()

    @authenticate
    def do_POST(self):
        return self.safety()
