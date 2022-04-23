""" 
Simple Authentication middleware based on a bearer token authentication.
Implemented as separate module so that it can be extended to add other auth strategies in future such as OAuth 2.0.
"""
from components.types import AuthToken
from dotenv import dotenv_values

LOCAL_ENV = dotenv_values(".env")
BEARER_TOKEN = LOCAL_ENV['BEARER_TOKEN']


def authenticate_user(provided_auth_token: AuthToken):
    """
    Implementation of a basic auth middleware.
    Method checks if user provided bearer token matches bearer token in .env file
    Returns True if match and False otherwise.
    """
    if isinstance(provided_auth_token, AuthToken):
        provided_auth_token = provided_auth_token.replace(
            'Bearer', '').replace(' ', '')
        return BEARER_TOKEN == provided_auth_token
    else:
        return False
