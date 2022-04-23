FROM ubuntu:focal-20220415

WORKDIR /app

RUN set -xe \
    && apt-get update -y \
    && apt-get install -y python3-pip

RUN apt-get install -y python3.8-venv

COPY . .

SHELL ["/bin/bash", "-c"] 

RUN python3 -m venv venv

RUN source ./venv/bin/activate

COPY requirements.txt requirements.txt

RUN pip3 install -r requirements.txt


CMD ["python3", "audit_log_microservice/main.py"] 

