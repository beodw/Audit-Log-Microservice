import time
import requests
import components
import unittest

service_discovery_endpoint = f'http://{components.helpers.HOST}:3000/service-discovery'

req_headers = {
    "Authorization": f"Bearer {components.helpers.BEARER_TOKEN}",
}


class RateLimitTest(unittest.TestCase):
    def test_gate_way_rate_limit(self):
        for i in range(1000):  # Spam gateway with 1000 requests.
            # exponential decay function to send requests in increasingly smaller time intervals
            wait = 10 * (0.25 ** i)
            time.sleep(wait)
            r = requests.get(
                service_discovery_endpoint,
                headers=req_headers,
            )
            if wait > 1:
                self.assertEqual(r.status_code, 200)
            else:
                self.assertEqual(r.status_code, 429)
