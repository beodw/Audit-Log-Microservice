from datetime import datetime, timedelta
from time import strptime
from typing import Any, Dict, List, Union
from components.types import CacheType, Event, Query, QueryResult


class Cache:
    """
    A distributed cache implemented as a globally accessible instance of this class declared at the bottom of this module.
    Cache uses a write-back approach and is loaded lazily i.e records are only added, from db, when a cache miss occurs. 
    The Cache is split into events, event_types and client caches. Each of which are a separate class inheritiing from this class.
    Splitting reduces the number of records to search through since only a subset of all caches are needed to complete certain read/write operations successfully.
    This increaces performance. Cache values are stored in a dict which gives an average of O(1) read and write time complexity.
    Lastly, cache is used in tandem with mutex locks to prevent race conditions when accessed by multiple instances of the micro-service.
    To Do:
        -> Implement cache a stand alone process like redis.
    """

    def __init__(self, values: Dict[str, Any]) -> None:
        self.values = values

    def __str__(self) -> str:
        return f'{self.values}'


class EventTypesCache(Cache):
    def __init__(self, values: CacheType) -> None:
        self.version = 0
        super().__init__(values)

    def add_event_type(self, data: Dict[str, Any], version: int) -> None:
        """ Add an event to cache. """
        id = data['_id']
        del data['_id']
        self.values[id] = data
        self.version = version

    def add_event_types(self, data: List[Dict[str, Any]], version: int) -> None:
        """ Add multiple events at once. """
        for event_type in data:
            if event_type.get('_id') not in self.values:
                id = event_type['_id']
                del event_type['_id']
                self.values[id] = event_type
        self.version = version

    def get_event_type(self, event_name: str) -> Union[Event, None]:
        """ Method to get a single event from cache. Returns event if found else None. """
        for event_type in self.values:
            event_type = self.values[event_type]
            if event_type.get('name') == event_name:
                return event_type
        return None

    def query_event_types(self, query: Query, logic: str) -> QueryResult:
        """ Query event types cache. Returns list of results if any or none otherwise. """
        result = []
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
        try:
            client = self.values[client_ip]

            last_request = client['last_request']
            last_request = datetime.strptime(last_request, "%Y-%m-%d %H:%M:%S.%f")

            _1_second = timedelta(seconds=1)
            diff = datetime.utcnow() - last_request

            return diff < _1_second
        except Exception as e:
            return False
