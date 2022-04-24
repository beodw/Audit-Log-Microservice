import json
import time
import unittest
import requests
import threading
import components
import socket


service_discovery_endpoint = f'http://{components.helpers.HOST}:3000/service-discovery'
req_headers = {
    "Authorization": f"Bearer {components.helpers.BEARER_TOKEN}",
}

reverse_proxy = components.GatewayServer(
    server_type='reverse_proxy',
    name="reverse proxy A",
    host=f'{components.helpers.HOST}',
    port=3000,
    request_handler=components.ReverseProxyHandler,
)


api_micro_service = components.MicroServiceServer(
    server_type='api_server',
    name="api_service",
    host=f'{components.helpers.HOST}',
    port=3002,
    request_handler=components.APIMicroServiceHandler,
)


def prevent_rate_limit():
    time.sleep(1)


class GatewayServerTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        flag = False
        # reverse_proxy.shutdown()

    @classmethod
    def setUpClass(cls) -> None:
        # Init and bind gateway server
        threading.Thread(target=reverse_proxy.bind).start()
        return super().setUpClass()

    def test_gateway_auth(self):
        # send a get request without bearer token must return http 401
        r = requests.get(service_discovery_endpoint, timeout=1)
        self.assertEqual(r.status_code, 401)
        # send requests with bearer token

        # invalid bearer token
        prevent_rate_limit()
        r = requests.get(
            service_discovery_endpoint,
            headers={
                'Authorization': 'Bearer INVALIDBEARERTOKEN',
            }
        )

        self.assertEqual(r.status_code, 401)

        # valid bearer token
        prevent_rate_limit()
        r = requests.get(
            service_discovery_endpoint,
            headers=req_headers,
        )
        self.assertEqual(r.status_code, 200)

        # send a post request
        prevent_rate_limit()
        r = requests.post(
            service_discovery_endpoint,
            headers=req_headers,
            data={'test': 'test'}
        )
        self.assertEqual(r.status_code, 400)

        # send a put request
        prevent_rate_limit()
        r = requests.put(
            service_discovery_endpoint,
            headers=req_headers,
            data={'test': 'test'}
        )
        self.assertEqual(r.status_code, 501)

    def test_service_registry(self):
        # Send a request to service discovery without any active instances of api.
        prevent_rate_limit()
        r = requests.get(
            service_discovery_endpoint,
            headers=req_headers,
        )

        expected_response = {
            "status": "Success",
            "payload": {
                "server_ip": "No active instances of service.",
            },
        }
        r = json.loads(r.text)

        self.assertDictEqual(r, expected_response)
        # Start an instance of api service and send a new request to service discovery.
        threading.Thread(target=api_micro_service.bind).start()
        # make get requests
        prevent_rate_limit()
        r = requests.get(
            service_discovery_endpoint,
            headers=req_headers,
        )

        expected_response = {
            "status": "Success",
            "payload": {
                "server_ip": "http://0.0.0.0:3002",
            },
        }

        r = json.loads(r.text)

        self.assertDictEqual(r, expected_response)
        # send post request
        prevent_rate_limit()
        r = requests.post(
            service_discovery_endpoint,
            headers=req_headers,
            data={'test': 'test'},
        )

        self.assertEqual(r.status_code, 400)

        # send put request
        prevent_rate_limit()
        r = requests.put(
            service_discovery_endpoint,
            headers=req_headers,
        )

        self.assertEqual(r.status_code, 501)

    def test_gate_way_multicast(self):
        # bind to group communication socket and see if gateway broadcasts messages.
        message, addr = components.helpers.group_socket.recvfrom(
            components.helpers.BUFFER_SIZE
        )

        self.assertEqual(
            message.decode('utf-8'),
            f'"{components.helpers.INTERNAL_AUTH_TOKEN}"',
        )
