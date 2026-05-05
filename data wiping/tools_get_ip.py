import socket

def get_lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        print(s.getsockname()[0])
    except Exception:
        print('127.0.0.1')
    finally:
        s.close()

if __name__ == '__main__':
    get_lan_ip()
