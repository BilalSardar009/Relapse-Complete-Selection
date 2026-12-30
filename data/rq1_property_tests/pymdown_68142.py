"""Property from the advisory: the figure number pattern does not backtrack without limit on a long run of digits."""
import signal
from pymdownx.blocks.caption import RE_FIG_NUM
def test_property():
    def h(*a): raise TimeoutError
    signal.signal(signal.SIGALRM,h); signal.alarm(5)
    try: RE_FIG_NUM.match('1'*60+'x')
    finally: signal.alarm(0)
