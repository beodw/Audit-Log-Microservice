import socket
import os
from dotenv import dotenv_values

# env vars.
LOCAL_ENV = dotenv_values(".env")
INTERNAL_AUTH_TOKEN = LOCAL_ENV['INTERNAL_AUTH_TOKEN']
BEARER_TOKEN = LOCAL_ENV['BEARER_TOKEN']

# Resources to manage service discovery within cluster.
LOCAL_HOST = '0.0.0.0'
GROUP_PORT = 5007
MULTICAST_TTL = 255
BUFFER_SIZE = 1024

group_socket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)
group_socket.bind((LOCAL_HOST, GROUP_PORT))


def getHost():
    st = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        st.connect(('10.255.255.255', 1))
        IP = st.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        st.close()
    return IP


HOST = getHost()

DB_URL = os.getenv('MONGODB_URI')
