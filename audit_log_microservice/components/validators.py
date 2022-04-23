from components.types import RequestBody, Query


class Validator:
    def __init__(self,) -> None:
        """ Constructor to define fields and corresponding validator func. """
        ...

    def validate(self,):
        """ Func to validate input """
        ...


class BaseEventTypeValidator(Validator):
    """ 
    Class for validating new event types. 
    ToDo:
        -> Use regex to implement more complex constraints such invalid character types for certain fields.
        -> Have client specify regex for each field in request body.
    """

    def __init__(self,) -> None:
        self.BASE_EVENT_TYPE_VALIDATOR = {
            'name': lambda type: len(type) > 1,
            'fields': lambda fields:  len(fields) > 0 if isinstance(fields, str) else len(fields) > 0,
            'description': lambda description: len(description) > 2,
        }
        self.error_message = 'Required parameter(s): [\'name\',\'fields\',\'description\',] must not be empty in request body.'

    def validate(self, pay_load: RequestBody) -> bool:
        """ Func to ensure that create new event type request has both the event type and its required fields. """
        param_count = len(self.BASE_EVENT_TYPE_VALIDATOR)
        for key in self.BASE_EVENT_TYPE_VALIDATOR:
            for field in pay_load:
                if field.lower() == key.lower():
                    if self.BASE_EVENT_TYPE_VALIDATOR[key](
                            pay_load[field]):
                        param_count -= 1
                        self.error_message = self.error_message.replace(
                            f'\'{key}\',', '')

        return False if param_count > 0 else True


class BaseEventValidator(Validator):
    """
    Class to validate fields common to all events.
    """

    def __init__(self,) -> None:
        self.BASE_EVENT_VALIDATOR = {
            'type': lambda name: len(name) > 1,
        }
        self.error_message = 'Required parameter \'type\' must be at least 2 characters.'

    def validate(self, pay_load: RequestBody) -> bool:
        """ Func to validate name a description. """
        param_count = len(self.BASE_EVENT_VALIDATOR)
        for key in self.BASE_EVENT_VALIDATOR:
            for field in pay_load:
                if key.lower() == field.lower():
                    if self.BASE_EVENT_VALIDATOR[key](pay_load[field]):
                        param_count -= 1
                        # self.error_message = self.error_message.replace(
                        #     f' \'{key}\'', '')

        return False if param_count > 0 else True


class QueryValidator(Validator):
    """ Class to validate that queries specficy the logic"""

    def __init__(self) -> None:
        self.QUERYVALIDATOR = {
            'logic': lambda x: x.lower() == 'and' or x.lower() == 'or',
            'fields': lambda x: x != 'logic'
        }
        self.error_message = 'Query must specify logic in request body. Values AND,OR.'

    def validate(self, query: Query) -> bool:
        """ Validate that logic field is included in req body and req body contains at least one field to query. """
        logic = query.get('logic')
        if logic == None:
            return False
        else:
            if not self.QUERYVALIDATOR['logic'](logic):
                return False
            for field in query:
                if 'logic' != field:
                    return True
            self.error_message = 'Request body must include fields to query'
            return False


class RequestAmountValidator(Validator):
    def __init__(self) -> None:
        self.AMOUNTVALIDATOR = {
            '_': lambda pay_load: pay_load.get('n') and pay_load.get('n') < 1000,
        }
        self.error_message = 'Amount n must be included, not empty, and less than 1000 in request body.'

    def validate(self, pay_load):
        return self.AMOUNTVALIDATOR['_'](pay_load)
