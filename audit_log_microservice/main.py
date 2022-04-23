import components
from threading import Thread

if __name__ == '__main__':
    """ 
    This is the entry point into the api service infrastructure
    It mocks an actual deployment by doing the following steps:
        1. Init and run main gateway process.
        2. Init and run multliple api micro-services to form a cluster of processes.
    """
    # 1.Init main gateway
    REVERSE_PROXY_PORT = 3000
    reverse_proxy = components.GatewayServer(
        server_type='reverse_proxy',
        name="reverse proxy A",
        host=f'{components.helpers.HOST}',
        port=REVERSE_PROXY_PORT,
        request_handler=components.ReverseProxyHandler,
    )
    Thread(target=reverse_proxy.bind).start()
    print(
        f'Service discovery running at 0.0.0.0:{REVERSE_PROXY_PORT}/service-discovery',
    )

    # 2.Init and run api micro-service
    MICRO_SERVICE_PORT = 3001
    api_micro_service_A = components.MicroServiceServer(
        server_type='api_server',
        name="api_service A",
        host='0.0.0.0',
        port=MICRO_SERVICE_PORT,
        request_handler=components.APIMicroServiceHandler,
    )
    Thread(
        name=api_micro_service_A.name,
        target=api_micro_service_A.bind,
    ).start()

    # 3. Init and run another api micro-service B
    MICRO_SERVICEB_PORT = 3002
    api_micro_service_B = components.MicroServiceServer(
        server_type='api_server',
        name="api_service B",
        host='0.0.0.0',
        port=MICRO_SERVICEB_PORT,
        request_handler=components.APIMicroServiceHandler,
    )
    Thread(
        name=api_micro_service_B.name,
        target=api_micro_service_B.bind,
    ).start()

    # 4. Init and run yet another api micro-service C
    MICRO_SERVICEC_PORT = 3003
    api_micro_service_C = components.MicroServiceServer(
        server_type='api_server',
        name="api_service C",
        host='0.0.0.0',
        port=MICRO_SERVICEC_PORT,
        request_handler=components.APIMicroServiceHandler,
    )
    Thread(
        name=api_micro_service_C.name,
        target=api_micro_service_C.bind,
    ).start()
