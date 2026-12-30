"""Property from the advisory: a command sent before the TLS handshake is not run inside the TLS session."""
import socket,ssl,trustme
from aiosmtpd.controller import Controller
from aiosmtpd.handlers import Sink
def test_property():
    ca=trustme.CA(); crt=ca.issue_cert('localhost'); sc=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); crt.configure_cert(sc)
    c=Controller(Sink(),hostname='127.0.0.1',port=18025,tls_context=sc); c.start()
    try:
        s=socket.create_connection(('127.0.0.1',18025),5); s.recv(999); s.settimeout(5); s.sendall(b'EHLO a\r\n'); g=b''
        while b'\r\n250 ' not in b'\r\n'+g: g+=s.recv(999)
        s.sendall(b'STARTTLS\r\nNOOP\r\n'); assert s.recv(999).startswith(b'220')
        cc=ssl.create_default_context(); ca.configure_trust(cc); t=cc.wrap_socket(s,server_hostname='localhost'); t.settimeout(1.5)
        try: extra=t.recv(999)
        except (TimeoutError,socket.timeout): extra=b''
        assert extra==b''
    finally: c.stop()
