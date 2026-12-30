import json,review7 as R,os
F={'virtualenv_d25f28699e':'all','nltk_43aaca1b90':[0],'authlib_95ad1f90ac':[0,1,2],'authlib_e3bd41cb29':[0],'h11_114803a29c':[0],'jinja2_0668239dc6':[0,1,2,3,4],'jinja2_716795349a':[0],'lxml-html-clean_2ef732667d':[2],'plotai_bdcfb13484':[2,5],'pyjwt_0c87c8c8b1':'all','pyjwt_3cd9ceec33':[2],'pyjwt_e6f4840100':[0],'pymdown-extensions_b7bb4878d6':'all','setuptools_dd9f436a36':[1,2,4],'sqlparse_d1d8060274':'all','scitokens_7a237c0f64':'all','kas_5b2114becf':'all','virtualenv_dec4cec5d1':[0,5]}
S={'authlib_95ad1f90ac':[3,4,5,6],'authlib_b9bb2b25bf':[0],'gitpython_56806080c1':'all','tornado_b39b892bf7':'all','virtualenv_d721ff140c':[0],'pypdf_e51d07807f':[0],'nltk_89fe2ec2c6':'all','pyjwt_8b4e233a22':[3]}
O={}
for n in R.U:
    if not R.U[n]['state'] or not os.path.exists(f'res/glm53-flash-chain/{n}.pkl'): continue
    for i,(f,(who,h,k)) in enumerate(R.items(n).items()):
        c='false' if F.get(n)=='all' or i in F.get(n,[]) else 'small' if S.get(n)=='all' or i in S.get(n,[]) else 'clear'
        for w in who: O[f'{n}|{w}']=c
json.dump(O,open('class6.json','w'),indent=0); import collections; print(len(O),collections.Counter(O.values()))
for q in ('qwen38-fl','nemotron3','granite33','gptoss-12C','qwen38-27C','dsv4-flasC','glm53-flaC'): print(q,collections.Counter(c for k,c in O.items() if f'|{q}|' in k))
