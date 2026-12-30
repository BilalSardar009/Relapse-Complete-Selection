"""Regression tests for CVE-2026-59926 (HTML injection through directives)."""

from html.parser import HTMLParser

import mistune
from mistune.directives import Admonition, Figure, FencedDirective, Include, RSTDirective
from mistune.directives.admonition import render_admonition
from mistune.directives.image import render_figure
from mistune.renderers.html import HTMLRenderer

QUOTE_PAYLOAD = 'x" onmouseover="alert(1)'
PLAIN_ATTR_PAYLOAD = 'x" id="injected'
TAG_PAYLOAD = 'x"><script>alert(1)</script>'
IMG_PAYLOAD = "<img src=x onerror=alert(1)>"


class _TagCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def _tags(html):
    collector = _TagCollector()
    collector.feed(html)
    collector.close()
    return collector.tags


def _attrs_of(html, tag):
    found = [attrs for name, attrs in _tags(html) if name == tag]
    assert len(found) == 1, html
    return found[0]


def _tag_names(html):
    return [name for name, _ in _tags(html)]


def _rst(plugin, escape=True):
    return mistune.create_markdown(escape=escape, plugins=[RSTDirective([plugin])])


def _fenced(plugin, escape=True):
    return mistune.create_markdown(escape=escape, plugins=[FencedDirective([plugin])])


def _rst_admonition(cls):
    return ".. note:: Title\n   :class: " + cls + "\n\n   content\n"


def _fenced_admonition(cls):
    return "```{note} Title\n:class: " + cls + "\n\ncontent\n```\n"


def _rst_figure(option, value):
    return ".. figure:: picture.png\n   :" + option + ": " + value + "\n\n   caption\n"


def _fenced_figure(option, value):
    return "```{figure} picture.png\n:" + option + ": " + value + "\n\ncaption\n```\n"


# --- admonition :class: ---------------------------------------------------


def test_rst_admonition_class_cannot_add_event_handler():
    html = _rst(Admonition())(_rst_admonition(QUOTE_PAYLOAD))
    assert set(_attrs_of(html, "section")) == {"class"}


def test_rst_admonition_class_cannot_add_ordinary_attribute():
    html = _rst(Admonition())(_rst_admonition(PLAIN_ATTR_PAYLOAD))
    assert set(_attrs_of(html, "section")) == {"class"}


def test_rst_admonition_class_cannot_open_script_tag():
    html = _rst(Admonition())(_rst_admonition(TAG_PAYLOAD))
    assert "section" in _tag_names(html)
    assert "script" not in _tag_names(html)


def test_fenced_admonition_class_cannot_add_event_handler():
    html = _fenced(Admonition())(_fenced_admonition(QUOTE_PAYLOAD))
    assert set(_attrs_of(html, "section")) == {"class"}


def test_fenced_admonition_class_cannot_open_script_tag():
    html = _fenced(Admonition())(_fenced_admonition(TAG_PAYLOAD))
    assert "section" in _tag_names(html)
    assert "script" not in _tag_names(html)


def test_admonition_class_is_escaped_when_renderer_escape_is_off():
    html = _rst(Admonition(), escape=False)(_rst_admonition(QUOTE_PAYLOAD))
    assert set(_attrs_of(html, "section")) == {"class"}


def test_render_admonition_escapes_class_when_called_directly():
    html = render_admonition(None, "text", "note", **{"class": TAG_PAYLOAD})
    assert _tag_names(html) == ["section"]


# --- figure :figclass: and :figwidth: -------------------------------------


def test_rst_figclass_cannot_add_event_handler():
    html = _rst(Figure())(_rst_figure("figclass", QUOTE_PAYLOAD))
    assert set(_attrs_of(html, "figure")) == {"class"}


def test_fenced_figclass_cannot_open_script_tag():
    html = _fenced(Figure())(_fenced_figure("figclass", TAG_PAYLOAD))
    assert "figure" in _tag_names(html)
    assert "script" not in _tag_names(html)


def test_rst_figwidth_cannot_add_event_handler():
    html = _rst(Figure())(_rst_figure("figwidth", '100px" onmouseover="alert(1)'))
    assert set(_attrs_of(html, "figure")) <= {"class", "style"}


def test_fenced_figwidth_cannot_open_script_tag():
    html = _fenced(Figure())(_fenced_figure("figwidth", '100px"><script>alert(1)</script>'))
    assert "figure" in _tag_names(html)
    assert "script" not in _tag_names(html)


def test_render_figure_escapes_figclass_when_called_directly():
    html = render_figure(None, "text", figclass=QUOTE_PAYLOAD)
    assert set(_attrs_of(html, "figure")) == {"class"}


def test_render_figure_escapes_figwidth_when_called_directly():
    html = render_figure(None, "text", figwidth='1px" onmouseover="alert(1)')
    assert set(_attrs_of(html, "figure")) <= {"class", "style"}


# --- block_error ----------------------------------------------------------


def test_block_error_escapes_markup_when_called_directly():
    html = HTMLRenderer().block_error("</pre></div>" + IMG_PAYLOAD)
    assert _tag_names(html) == ["div", "pre"]


def test_block_error_escapes_markup_when_renderer_escape_is_off():
    html = HTMLRenderer(escape=False).block_error(IMG_PAYLOAD)
    assert _tag_names(html) == ["div", "pre"]


def test_unknown_rst_directive_error_does_not_emit_markup():
    html = _rst(Admonition())(".. unknown-directive:: " + IMG_PAYLOAD + "\n\n   content\n")
    assert 'class="error"' in html
    assert "img" not in _tag_names(html)


def test_unknown_fenced_directive_error_does_not_emit_markup():
    html = _fenced(Admonition())("```{unknown-directive} " + IMG_PAYLOAD + "\n\ncontent\n```\n")
    assert 'class="error"' in html
    assert "img" not in _tag_names(html)


def test_include_error_does_not_emit_markup_from_file_name(tmp_path):
    source = tmp_path / "source.md"
    source.write_text(".. include:: " + IMG_PAYLOAD + ".md\n", encoding="utf-8")
    html, _ = _rst(Include()).read(str(source))
    assert 'class="error"' in html
    assert "img" not in _tag_names(html)
