def log(e):
    with open('proxy_error_logs.txt', 'a') as file:
        file.write(f'{e}\n')
