from components.errors import log
from components.auth import authenticate_user
""" Set of convenience methods to be used as decorators """


def authenticate(func):
    """ Apply auth logic as implemented in components.auth """

    def wrapper(self):
        if authenticate_user(provided_auth_token=self.headers.get('Authorization')):
            return func(self)
        return self.return_response_payload(status=401, message="Unauthorized")

    return wrapper


def _400(self, verb):
    """ Return 400 error. Do not use as decorator directly!"""
    return self.return_response_payload(status=400, message=f"only {verb} allowed.")


def post(func):
    """ Enforces only POST for any function decorated with this decorator """

    def wrapper(self):
        if self.command == "POST":
            return func(self)
        else:
            return _400(self, "POST")
    return wrapper


def get(func):
    """ Enforces only GET for any function decorated with this decorator """

    def wrapper(self):
        if self.command == "GET":
            return func(self)
        else:
            return _400(self, "GET")
    return wrapper


def db_event(func, *args, **kwargs):
    """ Decorator func to wrap all intteractions with db. Logs error if anything goes wrong in communicating with db. """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            log(e)
            return 0
    return wrapper
