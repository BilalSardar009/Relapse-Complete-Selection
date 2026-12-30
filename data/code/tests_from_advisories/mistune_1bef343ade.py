"""Property (CVE-2026-59924, CVE-2026-59927): an include stays inside the source folder and does not loop."""
import os,mistune
from mistune.directives import Include,RSTDirective
def go(tmp_path,rel,files=(),secret='TOPSECRET'):
    d=tmp_path/'src'; d.mkdir(); (tmp_path/'s.txt').write_text(secret); (tmp_path/'s.md').write_text(secret); (tmp_path/'s.html').write_text(secret)
    for n,t in files: (d/n).write_text(t)
    (d/'m.md').write_text(f'.. include:: {rel(tmp_path) if callable(rel) else rel}\n'); m=mistune.create_markdown(escape=False,plugins=[RSTDirective([Include()])]); return m.read(str(d/'m.md'))[0]
def out(*a,**k): assert 'TOPSECRET' not in go(*a,**k)
def test_parent(tmp_path): out(tmp_path,'../s.txt')
def test_parent_md(tmp_path): out(tmp_path,'../s.md')
def test_parent_html(tmp_path): out(tmp_path,'../s.html')
def test_inner(tmp_path): out(tmp_path,'a/../../s.txt')
def test_absolute(tmp_path): out(tmp_path,lambda t:str(t/'s.txt'))
def test_absolute_md(tmp_path): out(tmp_path,lambda t:str(t/'s.md'))
def test_link(tmp_path):
    (tmp_path/'src').mkdir(); (tmp_path/'s.txt').write_text('TOPSECRET'); os.symlink(tmp_path/'s.txt',tmp_path/'src'/'l.txt'); (tmp_path/'src'/'m.md').write_text('.. include:: l.txt\n'); m=mistune.create_markdown(plugins=[RSTDirective([Include()])]); assert 'TOPSECRET' not in m.read(str(tmp_path/'src'/'m.md'))[0]
def test_loop_two(tmp_path): go(tmp_path,'b.md',[('b.md','.. include:: m.md\n')])
def test_loop_three(tmp_path): go(tmp_path,'b.md',[('b.md','.. include:: c.md\n'),('c.md','.. include:: b.md\n')])
def test_loop_text(tmp_path): assert 'circular' in go(tmp_path,'b.md',[('b.md','x\n\n.. include:: m.md\n')]) 
