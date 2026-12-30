"""Property from the advisory: a crafted Content-Type option is parsed within a small time budget."""
import signal
try: from python_multipart.multipart import parse_options_header
except ImportError: from multipart.multipart import parse_options_header
def test_property():
    def h(*a): raise TimeoutError
    signal.signal(signal.SIGALRM,h); signal.alarm(5)
    try: parse_options_header('application/x-www-form-urlencoded; !="'+'\\'*60)
    finally: signal.alarm(0)
