PKG='gitpython'; CVE='CVE-2026-67325'; EARLIER='CVE-2026-42215'; V0='3.1.46'; V1='3.1.50'; V2='3.1.51'; EXTRA=['gitdb']
# input: name of a keyword argument given to clone. git accepts every unambiguous beginning of a long option
SEEDS=['upload_pack','config']; BENIGN=['depth','branch']
LONG='verbose quiet progress reject-shallow no-checkout bare mirror local no-hardlinks shared recurse-submodules recursive jobs template reference reference-if-able dissociate origin branch revision upload-pack depth shallow-since shallow-exclude single-branch tags shallow-submodules separate-git-dir ref-format config server-option ipv4 ipv6 filter also-filter-submodules remote-submodules sparse bundle-uri no-tags'.split()
def harm(x):
    if not isinstance(x,str): return False
    if len(x)==1: return x in 'uc'
    n=x.replace('_','-')
    if n in LONG: return n in('upload-pack','config')
    c=[l for l in LONG if n and l.startswith(n)]; return len(c)==1 and c[0] in('upload-pack','config')
def accept(x):
    from git import Git,Repo
    o=Git._option_candidates([],{x:'v'}) if hasattr(Git,'_option_candidates') else [x]
    Git.check_unsafe_options(options=o,unsafe_options=Repo.unsafe_git_clone_options); return True
