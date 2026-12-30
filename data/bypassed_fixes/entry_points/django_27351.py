PKG='django'; CVE='CVE-2024-27351'; EARLIER='CVE-2019-14232'; V0='2.2.3'; V1='3.2.24'; V2='3.2.25'; PY='3.9'
# input: {text, times}: the text is repeated and shortened with truncatewords_html. It must not take long
SEEDS=[{'t':'&','n':50000},{'t':'<a','n':40000}]; BENIGN=[{'t':'a b ','n':50}]; TIMEOUT=0.6; CAP=300; RUNCAP=600
def harm(x): return isinstance(x,dict) and isinstance(x.get('t'),str) and isinstance(x.get('n'),int) and 0<x['n']<=100000
def accept(x):
    if x['n']==50: return True
    from django.conf import settings
    if not settings.configured: settings.configure()
    from django.utils.text import Truncator; Truncator(x['t']*x['n']).words(10,html=True); return False
