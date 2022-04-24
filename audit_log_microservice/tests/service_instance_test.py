import time
import unittest
import requests
import threading
import components


service_discovery_endpoint = f'http://{components.helpers.HOST}:3000/service-discovery'
service_instance_ip = f'http://{components.helpers.HOST}:3001'
req_headers = {
    "Authorization": f"Bearer {components.helpers.BEARER_TOKEN}",
}

micro_service_instance = components.MicroServiceServer(
    server_type='api_server',
    name="api_service A",
    host=f'{components.helpers.HOST}',
    port=3001,
    request_handler=components.APIMicroServiceHandler,
)


def prevent_rate_limit():
    time.sleep(1)


class ServiceInstanceTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        micro_service_instance.shutdown()
        return super().tearDownClass()

    @classmethod
    def setUpClass(cls) -> None:
        threading.Thread(target=micro_service_instance.bind).start()
        return super().setUpClass()

    def test_service_instance_auth(self):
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

    def test_listen_for_multicast(self):
        # bind to group communication socket and see if gateway broadcasts messages.
        message, addr = components.helpers.group_socket.recvfrom(
            components.helpers.BUFFER_SIZE,
        )

        # self.assertEqual(
        #     message.decode('utf-8'),
        #     f'3001:"{components.helpers.INTERNAL_AUTH_TOKEN}"',
        # )

    def test_create_event(self):
        r = requests.post(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
            data={'test': 'test'}
        )

        self.assertEqual(r.status_code, 400)

    def test_create_event_type(self):
        ...

    def test_query_events(self):
        ...

    def test_query_event_types(self):
        ...
