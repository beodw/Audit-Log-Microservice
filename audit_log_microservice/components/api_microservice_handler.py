from datetime import datetime
import socketserver
from typing import Dict, Tuple
from types import FunctionType
from components.types import RequestBody
from components.decorators import post, get
from components.base_service import BaseService
from components.validators import QueryValidator
from components.validators import BaseEventTypeValidator, BaseEventValidator
from components.db import *


class APIMicroServiceHandler(BaseService):
    def __init__(self, request: bytes, client_address: Tuple[str, int], server: socketserver.BaseServer) -> None:
        self.ROUTES = {
            'events/create-event': self.create_event,
            'events/create-event-type': self.create_event_type,
            'events/query-events': self.query_events,
            'events/query-event-types': self.query_event_types,
        }
        self.req_body: RequestBody = None
        super().__init__(request, client_address, server)

    def parse_route(self, routes_dict: Dict[str, FunctionType],):
        self.path = self.path.strip('/')
        for route in routes_dict.keys():
            if route == self.path:
                return routes_dict[route]()
        return self.return_response_payload(status=404, message="Resource Not Found")

    def already_exists(self, message):
        return self.return_response_payload(message=message, status=409)

    def success(self, raw_result=None):
        return self.return_response_payload(**{'message': 'Success', 'raw_result': raw_result, 'status': 200} if raw_result else {'message': 'Success', 'status': 200})

    def not_found(self, message):
        return self.return_response_payload(status=404, message=message)

    @get
    def query_event_types(self,):
        """ 
        Returns an http response with a list of event types matching query parameters.
        This list is empty if no matching results are found.
        """
        # Ensure request params include the fields to query and the logic to apply.
        query_validator = QueryValidator()
        if not query_validator.validate(query=self.pay_load):
            return self.return_response_payload(message=query_validator.error_message, status=400)
        # check if cache version is up to date. If not then query db else get result from cache.
        event_types_version = get_event_types_version()
        query_logic = self.pay_load.get('logic')
        del self.pay_load['logic']
        if event_types_version != self.server.event_types_cache.version:
            result = list(
                query_event_types_collection(
                    query=self.pay_load,
                    logic=query_logic,
                ),
            )

            # if result is not empty list add to cache.
            if result:
                self.server.event_types_cache.add_event_types(
                    data=result,
                    version=event_types_version,
                )
            return self.return_response_payload(message="Success", status=200, raw_result=result)
        else:
            self.server.event_types_cache_mutex.acquire()
            result = self.server.event_types_cache.query_event_types(
                query=self.pay_load,
                logic=query_logic,
            )
            self.server.event_types_cache_mutex.release()

            return self.return_response_payload(message="Success", status=200, raw_result=result)

    @get
    def query_events(self,):
        """
        Returns an http response with a list of events matching query parameters.
        This list is empty if no matching results are found.
        """
        # Ensure request params include the fields to query and the logic to apply.
        query_validator = QueryValidator()
        if not query_validator.validate(query=self.pay_load):
            return self.return_response_payload(message=query_validator.error_message, status=400)
        # Query events in DB directly since caching events would not be suitable for a write intensive application.
        query_logic = self.pay_load.get('logic')
        del self.pay_load['logic']
        result = query_events_collection(
            query=self.pay_load, logic=query_logic)
        if not result:
            return self.return_response_payload(message='Could not find any matching events', status=404)
        else:
            docs = []
            for doc in result:
                del doc['_id']
                docs.append(doc)
            return self.return_response_payload(raw_result=docs, message="Success", status=200)

    @post
    def create_event_type(self,):
        """
        Returns an http 200 if successful or if event already exists. Returns 503 otherwise.
        """
        # Ensure request params include all the values common to all event types i.e. name, description and fields.
        base_event_validator = BaseEventTypeValidator()
        if not base_event_validator.validate(pay_load=self.pay_load):
            return self.return_response_payload(message=base_event_validator.error_message, status=400)
        # Check version of event types collection.
        # If event_types_cache version == event_types_collection version then search cache and return already exists.
        if self.server.event_types_cache.version == get_event_types_version():
            result = self.server.event_types_cache.get_event_type(
                event_name=self.pay_load['name'])
            if result:
                return self.already_exists(f"Event type with name '{self.pay_load['name']}' already exists")

        # Search event_types collection. If found return already exists.
        # Else write new event to db, increment event_types versiono and update cache.
        result = get_event_type(event={'name': self.pay_load.get('name')})
        if result:
            return self.already_exists(f"Event type with name '{self.pay_load['name']}' already exists")
        result = write_to_event_types_collection(data=self.pay_load)
        if result == 0:
            return self.return_response_payload(message="Service Down. Please report to admin.", status=503)
        elif result['status'] == 1:
            version = increment_event_types_version()
            self.server.event_types_cache.add_event_type(
                data=self.pay_load,
                version=version,
            )
            return self.return_response_payload(raw_result=[{"Event Type Schema": self.pay_load['fields']}], message="Sucessfully added new event type.", status=200)

    @post
    def create_event(self,):
        """
        Returns http 200 if event schema matches a previously defined event type. 
        Returns 400 if event schema does not match any event type
        Returns 404 if speciffied event type not found.
        Return 503 if error reading or writing too db.
        """
        # Ensure that request has 'type' parameter which specifies the event type to be created.
        base_event_validator = BaseEventValidator()
        if not base_event_validator.validate(pay_load=self.pay_load):
            return self.return_response_payload(message=base_event_validator.error_message, status=400)
        # check if event_types_cache is up to date i.e event_types_cache.version == event_types_version in db. If so then query cache for event type.
        #  If not found return error.
        event_types_collection_version = get_event_types_version()
        if self.server.event_types_cache.version == event_types_collection_version:
            result = self.server.event_types_cache.get_event_type(
                event_name=self.pay_load.get('type'))
            if not result:
                return self.not_found(message=f"Event type '{self.pay_load.get('type')}' not found. Try defining it at /events/create-event-types")
        # If event_types_cache version != event_types version. Query event_types collection in db.
        # If not found return error
        result = get_event_type(
            event={
                'name': self.pay_load.get('type'),
            },
        )
        if result == 0:
            return self.return_response_payload(message="Service Down. Please report to admin.", status=503)
        if not result:
            return self.not_found(message=f"Event type '{self.pay_load.get('type')}' not found. Try defining it at /events/create-event-types")

        # Add event type from db to cache and update cache version to match event_types collection version.
        self.server.event_types_cache.add_event_type(
            data=result,
            version=event_types_collection_version,
        )
        event_type = self.pay_load['type']
        del self.pay_load['type']
        # check if event conforms to event-type schema
        fields = None
        if isinstance(result.get('fields'), str):
            fields = set([result.get('fields')])
        else:
            fields = set(result.get('fields'))
        if set(self.pay_load.keys()) != fields:
            return self.return_response_payload(raw_result={f'{event_type} Schema': result.get('fields')}, message=f"Event does not conform to event type schema for event type: {event_type}", status=400)
        # write event to db.
        self.pay_load['time_stamp'] = str(datetime.utcnow())
        result = write_to_events_collection(
            data={
                'type': event_type,
                **self.pay_load,
            },
        )
        if result == 0:
            return self.return_response_payload(message="Service Down. Please report to admin.", status=503)
        elif result['status'] == 1:
            return self.success()

    def process_request(self):
        """ 
        Method to hand over request to ROUTES dict defined in constructor.
        To do:
            ->  In future implement routes in separate file. 
                This is better separation of concerns and would be more maintainable in large projects with many routes
        """
        # print(f'Node {self.server.server_name} Processing request to', self.path)
        return self.parse_route(routes_dict=self.ROUTES)
