"""Property (CVE-2026-59926): text from a directive cannot leave its attribute or element."""
import mistune
from mistune.directives import Admonition,Figure,Image,RSTDirective,FencedDirective
def md(t,f=RSTDirective): return mistune.create_markdown(escape=True,plugins=[f([Admonition(),Figure(),Image()])])(t)
B='x"onclick="a'
def ok(h): assert '"onclick="' not in h and '<script>' not in h
def test_admonition(): ok(md('.. note:: t\n   :class: '+B+'\n\n   b\n'))
def test_admonition_tag(): ok(md('.. warning:: t\n   :class: "><script>\n\n   b\n'))
def test_admonition_fenced(): ok(md('```{note} t\n:class: '+B+'\n\nb\n```\n',FencedDirective))
def test_figclass(): ok(md('.. figure:: a.png\n   :figclass: '+B+'\n\n   b\n'))
def test_figclass_tag(): ok(md('.. figure:: a.png\n   :figclass: "><script>\n\n   b\n'))
def test_figwidth(): ok(md('.. figure:: a.png\n   :figwidth: '+B+'\n\n   b\n'))
def test_figwidth_tag(): ok(md('.. figure:: a.png\n   :figwidth: "><script>\n\n   b\n'))
def r(): return mistune.HTMLRenderer(escape=True)
def test_error(): ok(r().block_error('<script>'))
def test_error_attr(): ok(r().block_error('<b a="x"onclick="a">'))
def test_error_unknown(): assert '<i>' not in r().block_error('<i>')
from mistune.directives.admonition import render_admonition
from mistune.directives.image import render_figure
def test_direct_admonition(): ok(render_admonition(r(),'t','note',**{'class':B}))
def test_direct_figclass(): ok(render_figure(r(),'t',figclass=B))
def test_direct_figwidth(): ok(render_figure(r(),'t',figwidth=B))
def test_direct_figwidth_align(): ok(render_figure(r(),'t',align='left',figwidth='1"><script>'))
