"""The regression check proposed in the advisory: a short run without a closing mark is rendered within a small time budget."""
import signal,markdown,pytest
def render(e,t):
    def h(*a): raise TimeoutError
    signal.signal(signal.SIGALRM,h); signal.alarm(5)
    try: markdown.markdown(t,extensions=[e])
    finally: signal.alarm(0)
@pytest.mark.parametrize('e,t',[('pymdownx.caret','^a'+'^'*44+'b'),('pymdownx.tilde','~a'+'~'*44+'b'),('pymdownx.betterem','_a'+'_'*44+'b'),('pymdownx.magiclink','http://a'+'.'*40+' ')])
def test_property(e,t): render(e,t)
