import socket

def test():
    req = (
        "POST /api/chat HTTP/1.1\r\n"
        "Host: 127.0.0.1:5000\r\n"
        "Content-Type: application/x-www-form-urlencoded\r\n"
        "Content-Length: 35\r\n"
        "Connection: close\r\n\r\n"
        "message=hi friday&thread_id=test1"
    )
    
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect(("127.0.0.1", 5000))
    s.sendall(req.encode())
    
    response = b""
    while True:
        chunk = s.recv(4096)
        if not chunk:
            break
        response += chunk
        print("Received", len(chunk), "bytes")
        print(chunk.decode(errors='ignore'))

if __name__ == "__main__":
    test()
