from datetime import datetime, timedelta
from threading import Lock
from time import strptime
from typing import Any, Dict, List, Union
from components.types import CacheType, Event, Query, QueryResult


class Cache:
    """
    Implementation of distributed cache in production would use Redis.
    For the purpose of this project it is implemented as an object in this module.
    Cache uses a write-back approach and an LRU eviction policy. It is split into events and event_types which are the two objects in this module.
    Splitting reduces the number of records to be search which increaces performance.
    Also, the caches are sorted and searched using binary search which futher increases performance.
    Lastly, cache is equipped with mutex locks to prevent race conditions when accessed by multiple instances of the micro-service.
    """

    def __init__(self, values: Dict[str, Any]) -> None:
        self.values = values

    def __str__(self) -> str:
        return f'{self.values}'


# class EventsCache(Cache):

#     def __init__(self, values: CacheType) -> None:
#         super().__init__(values)

#     def get_event(self, event: Event) -> Union[Event, None]:
#         """ Method to get a single event. """
#         events_cache_mutex.acquire()
#         for event in self.values:
#             if self.values[event] == event:
#                 return event
#         events_cache_mutex.release()
#         return None

#     def query_events(self, query: Query, logic: str = 'AND') -> QueryResult:
#         """ Method to query cache values. Takes query as list of dict which. Returns False if not found and returns result as a list of dict otherwise. """
#         result = []
#         events_cache_mutex.acquire()
#         print('searching in cache')
#         if logic.lower() == 'and':
#             # print(self.values, logic)
#             result = []
#         elif logic.lower() == 'or':
#             # print(self.values, logic)
#             result = []
#         events_cache_mutex.release()
#         return result

#     def add_event(self, data: Event) -> Union[bool, None]:
#         """ Method to add an event to cache. """
#         if len(data) == 0:
#             return
#         events_cache_mutex.acquire()
#         self.values[data['id']] = data['event']
#         events_cache_mutex.release()

#     def get_amount(self, collection_name: str, n: int) -> Union[List[Dict[str, Dict[str, List]]], bool]:
#         """ Returns list of dict or False if no elements found. """
#         if len(self.values) < n and n < 1000:  # read from db if cache doesn't have enough values.
#             return db.get_amount(collection_name=collection_name, n=n)
#         return [*self.values]


class EventTypesCache(Cache):
    def __init__(self, values: CacheType) -> None:
        self.version = 0
        super().__init__(values)

    def add_event_type(self, data: Dict[str, Any], version: int) -> None:
        """ Add an event to cache. """
        event_types_cache_mutex.acquire()
        id = data['_id']
        del data['_id']
        self.values[id] = data
        event_types_cache_mutex.release()
        self.version = version

    def add_event_types(self, data: List[Dict[str, Any]], version: int) -> None:
        """ Add multiple events at once. """
        event_types_cache_mutex.acquire()
        for event_type in data:
            if event_type.get('_id') not in self.values:
                id = event_type['_id']
                del event_type['_id']
                self.values[id] = event_type
        self.version = version
        event_types_cache_mutex.release()

    def get_event_type(self, event_name: str) -> Union[Event, None]:
        """ Method to get a single event from cache. Returns event if found else None. """
        event_types_cache_mutex.acquire()
        for event_type in self.values:
            event_type = self.values[event_type]
            if event_type.get('name') == event_name:
                event_types_cache_mutex.release()
                return event_type
        event_types_cache_mutex.release()
        return None

    def query_event_types(self, query: Query, logic: str) -> QueryResult:
        """ Query event types cache. Returns list of results if any or none otherwise. """
        result = []
        event_types_cache_mutex.acquire()
        for id in self.values:
            event_type = self.values[id]
            if logic.lower() == "and":
                if query.items() <= event_type.items():
                    result.append(event_type)
            elif logic.lower() == "or":
                for val in query:
                    if isinstance(event_type.get(val), list):
                        if isinstance(query[val], list):
                            for sub_query in query[val]:
                                if sub_query in event_type.get(val):
                                    result.append(event_type)
                                    break
                        elif query[val] in event_type.get(val):
                            result.append(event_type)
                            break
                    elif event_type.get(val) != None and event_type.get(val) in query[val]:
                        result.append(event_type)
        event_types_cache_mutex.release()
        return result


class ClientsCache(Cache):
    def __init__(self, values: Dict[str, Any]) -> None:
        super().__init__(values)

    def add_client(self, client_ip: str) -> None:
        self.values[client_ip] = {
            'last_request': str(datetime.utcnow()),
        }

    def does_client_exist(self, client_ip: str) -> bool:
        return True if self.values.get(client_ip) else False

    def check_request_rate(self, client_ip: str) -> bool:
        client = self.values[client_ip]

        last_request = client['last_request']
        last_request = datetime.strptime(last_request, "%Y-%m-%d %H:%M:%S.%f")

        _1_second = timedelta(seconds=1)
        diff = datetime.utcnow() - last_request

        return diff < _1_second


event_types_cache_mutex = Lock()
clients_cache_mutex = Lock()

clients_cache = ClientsCache(values={})
event_types_cache = EventTypesCache(values={})
