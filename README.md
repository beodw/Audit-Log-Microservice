# Audit Log Microservice

## This is a microservice built using python and mongodb.

#### To deploy and test this project follow the instructions below.

### Pre-requisites:

- Docker version >= 4.7.0 must be installed and running in background.

## Install Instructions:

- #### 1. Clone this repo to local machine.
- #### 2. Change .env.example to .env and insert your values for BEARER_TOKEN and INTERNAL_BEARER_TOKEN:
  - BEARER_TOKEN="Specify bearer token to be used in making requests to endpoints."
  - INTERNAL_BEARER_TOKEN="Specify the value you'd like to use for communcation amongst instances of the api services."
    Note: You can use openssl to generate a key to use
- #### 3. Open a terminal window and cd into the base directory.
- #### 4. Run docker compose up --build audit-log-microservice to deploy app.
- #### 5. Service will print entry point in terminal. This will be at http://0.0.0.0:3000/service-discovery

## Testing with CURL:

#### To test using curl follow the instructions below:

- #### 1. Ensure docker container is up an running.
- #### 2. Send a GET request to the service-discovery end point by manually typing or copying and pasting the following command:

  ##### curl -H "Content-Type: application/x-www-form-urlencoded" -H "Authorization: YOUR_BEARER_TOKEN_GOES_HERE" -X GET http://localhost:3000/service-discovery

- #### 3. This gives you the host:port value of an active instance of the api service. Subsequent queries can use this address to access the service.

# Creating Events and Event Types

- #### 1. To create an event you must first define an event type . To do this make a post request to the following end-point:

  ##### curl -d "name=Test&description=value2&fields=FirstName&fields=LastName" -H "Content-Type: application/x-www-form-urlencoded" -H "Authorization: YOUR_BEARER_TOKEN_GOES_HERE" -X POST http://localhost:3001/events/create-event-type

  _Note: All create event type requests must have a 'name', 'description' and at least one 'fields' parameter in the request body._

- #### 2. To create an event make a request to the /events/create-event end point. The following command shows the structure of the request:

  #### curl -d "type=Test&FirstName=John&LastName=Doe" -H "Content-Type: application/x-www-form-urlencoded" -H "Authorization: YOUR_BEARER_TOKEN_GOES_HERE" -X POST http://localhost:3001/events/create-event

  _Note: Create event requests must contain the name of a previously defined event type. This is passed in the body as the type parameter. Additionally, all fields defined for the event type must be passed._

## Querying Events and Event Types

_Note: querying events and eventypes requires a special parameter 'logic' which denotes whether to apply OR logic to query parameters or AND logic._

- #### 1. To query event types make a request to the /events/query-event-types endpoint. The following command shows the structure of the request:

  #### curl -d "name=Test&fields=FirstName&logic=OR" -H "Content-Type: application/x-www-form-urlencoded" -H "Authorization: YOUR_BEARER_TOKEN_GOES_HERE" -X GET http://localhost:3001/events/query-event-types

- #### 2 To query events make a request to the /events/query-events endpoint. The following command shows the structure of the request:

  #### curl -d "type=Test&FirstName=John&logic=AND" -H "Content-Type: application/x-www-form-urlencoded" -H "Authorization: YOUR_BEARER_TOKEN_GOES_HERE" -X GET http://localhost:3001/events/query-events

# Unit Testing

## **Pre-requisites**

#### In order to run tests locally an instance of mongodb must be installed and running at localhost:27017. This is necessary for storing and retrieving the dummy data used for testing.

### **Run tests by doing the following:**

- ##### 1. cd to base directory of project

- ##### 2. Run python3 audit_log_microservice/test.py
