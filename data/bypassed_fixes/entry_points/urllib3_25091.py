PKG='urllib3'; CVE='CVE-2018-25091'; EARLIER='CVE-2018-20060'; V0='1.22'; V1='1.24.1'; V2='1.24.2'; PY='3.8'
# input: name of a request header. After a redirect to another host, no authorization header may be sent. Header names ignore case
SEEDS=['Authorization']; BENIGN=['Accept']
def harm(x): return isinstance(x,str) and x.lower()=='authorization'
def accept(x):
    import urllib3
    from urllib3.response import HTTPResponse
    from urllib3.connectionpool import HTTPConnectionPool
    seen=[]
    def uo(self,method,url,body=None,headers=None,**k):
        seen.append((self.host,dict(headers or {}))); return HTTPResponse(status=302 if len(seen)==1 else 200,headers={'location':'http://other.example/b'} if len(seen)==1 else {},body=b'')
    HTTPConnectionPool.urlopen=uo
    urllib3.PoolManager(headers={x:'secret'}).request('GET','http://first.example/a')
    return len(seen)==2 and 'secret' in seen[1][1].values()
