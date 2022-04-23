from typing import Dict, Union
from components.types import Query, EventData, QueryResult, WriteResult, Event
from components.decorators import db_event
from components.errors import log
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from components.helpers import DB_URL

try:
    # localhost does not need to be specified.
    client = MongoClient(host=DB_URL)
except ConnectionFailure as cf:
    print(str(cf))
    log(cf)

audit_log_db = client['audit_log_db']  # creates db if it doesn't exist.

# check if 'event_types', 'event_types_version' and 'events' collections exist.
# create these collections if not found.
collection_names = audit_log_db.list_collection_names()

if 'event_types' not in collection_names:
    audit_log_db.create_collection('event_types')

if 'event_types_version' not in collection_names:
    audit_log_db.create_collection('event_types_version')
    audit_log_db['event_types_version'].insert_one({'version': 0})

if 'events' not in collection_names:
    audit_log_db.create_collection('events')

event_types_collection, event_types_version, events_collection = \
    audit_log_db['event_types'], audit_log_db['event_types_version'], audit_log_db['events']


@db_event
def get_amount(collection_name: str, n: int) -> Union[QueryResult, int]:
    """ 
    Returns a number of records, n, from specified collection.
    If collection does not exist raise not found error.
    Returns all elements if collection contains less than specified number n.
    """
    if ...:
        return [{}]
    else:
        raise Exception('Events not found')


@db_event
def get_event_type(event: Dict[str, str]) -> Union[Event, None]:
    """ Fetch an event from db. Returns event if found else returns None. """
    return event_types_collection.find_one(filter=event)


@db_event
def query_events_collection(query: Query, logic: str) -> Union[QueryResult, None]:
    """ Query events collection returns list of dict if successful else returns None. If DB connection error returns 0. """
    logic = logic.lower()
    if logic == "and":
        return events_collection.find(query)
    elif logic == "or":
        query_list = []
        for key in query:
            if isinstance(query[key], list):
                for val in query[key]:
                    query_list.append({key: val})
            else:
                query_list.append({key: query[key]})
        return events_collection.find(
            {
                '$or': query_list
            }
        )


@db_event
def query_event_types_collection(query: Query, logic: str) -> Union[QueryResult, None]:
    """ Query event types collection. Returns dict if exists else returns None. If DB connection error returns 0. """
    logic = logic.lower()
    if logic == "and":
        return event_types_collection.find(query)
    elif logic == "or":
        query_list = []
        for key in query:
            if isinstance(query[key], list):
                for val in query[key]:
                    query_list.append({key: val})
            else:
                query_list.append({key: query[key]})
        return event_types_collection.find(
            {
                '$or': query_list
            }
        )


@db_event
def get_event_types_version() -> int:
    return event_types_version.find()[0]['version']


@db_event
def increment_event_types_version() -> int:
    """ Update event types version. """
    version = event_types_version.find()[0]  # get first element
    # update that element
    event_types_version.update_one(
        {
            'version': version['version'],
        },
        {
            '$set': {'version': version['version'] + 1},
        },
    )
    return version['version'] + 1


@db_event
def write_to_events_collection(data: EventData) -> WriteResult:
    """ Add new event to db. Returns 0 if unable to add to db else returns dict with status key == 1."""
    result = events_collection.insert_one(data)
    return {'id': result.inserted_id, 'status': 1}


@db_event
def write_to_event_types_collection(data: EventData) -> WriteResult:
    """ Add new event type to db. Returns 0 if unable to add to db else returns dict containing inserted record id and status == 1."""
    result = event_types_collection.insert_one(data)
    return {'id': result.inserted_id, 'status': 1}
