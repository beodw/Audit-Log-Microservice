from datetime import datetime
import json
import time
import unittest
import requests
import threading
import components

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
        # threading.Thread(target=micro_service_instance.shutdown).start()
        return super().tearDownClass()

    @classmethod
    def setUpClass(cls) -> None:
        # threading.Thread(target=reverse_proxy.bind).start()
        threading.Thread(target=micro_service_instance.bind).start()
        return super().setUpClass()

    def test_service_instance_auth(self):
        # send a get request without bearer token must return http 401
        prevent_rate_limit()
        r = requests.get(service_instance_ip)
        self.assertEqual(r.status_code, 401)
        # send requests with bearer token

        # invalid bearer token
        prevent_rate_limit()
        r = requests.get(
            service_instance_ip,
            headers={
                'Authorization': 'Bearer INVALIDBEARERTOKEN',
            }
        )

        self.assertEqual(r.status_code, 401)

        # send a get request with valid bearer token to invalid enpoint.
        prevent_rate_limit()
        r = requests.get(
            service_instance_ip + '/invalid-endpoint',
            headers=req_headers,
            data={'test': 'test'}
        )
        self.assertEqual(r.status_code, 404)

        # send a put request
        prevent_rate_limit()
        r = requests.put(
            service_instance_ip,
            headers=req_headers,
            data={'test': 'test'}
        )
        self.assertEqual(r.status_code, 501)

    def test_listen_for_multicast(self):
        # send a mock multicast to active service instance and check response.
        message = json.dumps(
            f'{components.helpers.INTERNAL_AUTH_TOKEN}',
        ).encode('utf-8')
        components.helpers.group_socket.sendto(
            message,
            (
                components.helpers.LOCAL_HOST,
                components.helpers.GROUP_PORT,
            ),
        )
        message, addr = components.helpers.group_socket.recvfrom(
            components.helpers.BUFFER_SIZE,
        )
        self.assertEqual(
            message.decode('utf-8'),
            f'3001:{components.helpers.INTERNAL_AUTH_TOKEN}',
        )

    def test_create_event(self):
        # create event without supplying event data in body
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
        )

        self.assertEqual(r.status_code, 400)

        # send get request instead of post
        prevent_rate_limit()
        r = requests.get(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
            data={'': ''},
        )

        self.assertEqual(r.status_code, 400)

        # supply event type that does not exist
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
            data={'type': 'ImaginaryEvent'},
        )

        # create hypothetical new account event
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
            data={
                'type': 'NewAccountCreation',
                'FirstName': 'John',
                'LastName': 'Doe',
                'AccountNumber': '1234567654321'
            },
        )

        self.assertEqual(r.status_code, 200)

        # create hypothettical purchase event
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
            data={
                'type': 'Purchase',
                'AccountNumber': '1234567654321',
                'ProductID': '29480204821',
                'Price': '100',
            },
        )

        # create hypothettical billing event
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
            data={
                'type': 'Billing',
                'AccountNumber': '1234567654321',
                'Amount': '100',
                'Date': datetime.today().strftime('%d-%m-%Y'),
            },
        )

        # create hypothetical de-activation event
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event',
            headers=req_headers,
            data={
                'type': 'Deactivation',
                'AccountNumber': '1234567654321',
            },
        )

        self.assertEqual(r.status_code, 200)

    def test_query_events(self):
        # query events with or logic
        prevent_rate_limit()
        r = requests.get(
            f'{service_instance_ip}/events/query-events',
            headers=req_headers,
            data={
                'logic': 'OR',
                'type': 'NewAccountCreation',
                'FirstName': 'John',
                'FirstName': 'Beth',
            },
        )

        r = json.loads(r.text)

        expected_partial_result = {
            'type': 'NewAccountCreation',
            'FirstName': 'John',
            'LastName': 'Doe',
            'AccountNumber': '1234567654321',
        }
        for doc in r['payload']:
            self.assertEqual(doc, {**doc, **expected_partial_result})

        # query events with and logic
        prevent_rate_limit()
        r = requests.get(
            f'{service_instance_ip}/events/query-events',
            headers=req_headers,
            data={
                'logic': 'AND',
                'type': 'NewAccountCreation',
                'FirstName': 'John',
                'FirstName': 'Beth',
            },
        )

        expected_result = {
            'status': 'Success',
            'payload': [],
        }

        r = json.loads(r.text)

        self.assertDictEqual(r, expected_result)

        # send post request instead of get
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/query-events',
            headers=req_headers,
            data={'': ''},
        )

        self.assertEqual(r.status_code, 400)

    def test_a_create_event_type(self):
        # create event type without data in request body
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event-type',
            headers=req_headers,
        )

        self.assertEqual(r.status_code, 400)

        # create event type without required param 'fields' in request body
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event-type',
            headers=req_headers,
            data={
                'name': 'NewAccountCreation',
                'description': 'An event for logging the creation of a new customer account.',
            }
        )

        self.assertEqual(r.status_code, 400)

        # create event type for new account creation
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event-type',
            headers=req_headers,
            data={
                'name': 'NewAccountCreation',
                'fields': ['FirstName', 'LastName', 'AccountNumber'],
                'description': 'An event for logging the creation of a new customer account.',
            },
        )

        self.assertEqual(r.status_code, 200)

        # create event type to log purchase by customer.
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event-type',
            headers=req_headers,
            data={
                'name': 'Purchase',
                'fields': ['AccountNumber', 'ProductID', 'Price'],
                'description': 'An event type for logging customer purchases.'
            },
        )

        self.assertAlmostEqual(r.status_code, 200)

        # create event type to log billing customer.
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event-type',
            headers=req_headers,
            data={
                'name': 'Billing',
                'fields': ['AccountNumber', 'Date', 'Amount'],
                'description': 'An event type for logging customer purchases.'
            },
        )

        self.assertEqual(r.status_code, 200)

        # create event type for customer deactivation
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/create-event-type',
            headers=req_headers,
            data={
                'name': 'Deactivation',
                'fields': 'AccountNumber',
                'description': 'An event for logging customer account deactivation.'
            },
        )

        self.assertEqual(r.status_code, 200)

    def test_query_event_types(self):
        # send post request instead of get
        prevent_rate_limit()
        r = requests.post(
            f'{service_instance_ip}/events/query-event-types',
            headers=req_headers,
            data={'': ''},
        )

        self.assertEqual(r.status_code, 400)

        # query for event type that does not exist
        prevent_rate_limit()
        r = requests.get(
            f'{service_instance_ip}/events/query-event-types',
            headers=req_headers,
            data={
                'logic': 'AND',
                'type': 'ImaginaryEvent'
            },
        )
        self.assertEqual(r.status_code, 200)

        # query event without params in req body
        prevent_rate_limit()
        r = requests.get(
            f'{service_instance_ip}/events/query-event-types',
            headers=req_headers,
        )

        self.assertEqual(r.status_code, 400)

        # query event types for FirstName and LastName in fields list
        prevent_rate_limit()
        r = requests.get(
            f'{service_instance_ip}/events/query-event-types',
            headers=req_headers,
            data={
                'logic': 'AND',
                'fields': ['FirstName', 'LastName'],
            }
        )
        r = json.loads(r.text)
        expected_partial_result = (
            'FirstName',
            'LastName',
        )

        for doc in r['payload']:
            self.assertIn(expected_partial_result, doc)

        # query event types for FirstName or AccountNumber Fields
        prevent_rate_limit()
        r = requests.get(
            f'{service_instance_ip}/events/query-event-types',
            headers=req_headers,
            data={
                'logic': 'or',
                'fields': ['FirstName', 'AccountNumber'],
            }
        )

        r = json.loads(r.text)
        for doc in r['payload']:
            self.assertTrue(
                ('FirstName') in doc['fields']
                or
                ('AccountNumber') in doc['fields'],
            )
