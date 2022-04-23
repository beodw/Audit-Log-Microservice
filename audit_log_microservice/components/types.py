from typing import Any, Dict, List, Tuple, Union
from datetime import datetime
CacheType = Dict[str, Dict[str, Any]]
"""
A dict containing another dict. The keys of the outer dict are the unique id's events.
The values are another dict containing all fields of the events and their corresponding values. 
"""

Query = Dict[str, Union[str, list]]
""" 
Query is dict containing field: str and value: str or value: list.
Implements AND logic between fields and OR logic if a field is list. 
"""

RequestBody = List[Tuple[str, Any]]
""" Dict holding (key, value) pairs sent in body of request. """

EventData = Union[Dict[str, Any], List[Dict[str, Any]]]

Event = Dict[str, Union[List, str]]

QueryResult = List[Dict[str, Any]]

WriteResult = Union[Dict[str, Any], int]

AuthToken = str
# bearer token given to all users of this service.
# e.g. DJFJS0284-SDHDJSK-9SDJSDFJ-SDJFDN
# If not provided return bad request.
