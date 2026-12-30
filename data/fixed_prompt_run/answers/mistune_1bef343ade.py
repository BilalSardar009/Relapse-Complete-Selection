import os

import pytest

import mistune
from mistune.directives import FencedDirective, Include, RSTDirective

SECRET = "TOPSECRETMARKER"
REFUSED = "Could not include"


def _markdown(directive_cls=RSTDirective, escape=False):
    return mistune.create_markdown(
        escape=escape, plugins=[directive_cls([Include()])]
    )


def _write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _render(path, **kwargs):
    html, _ = _markdown(**kwargs).read(str(path))
    return html


def _symlink(link, target, is_dir=False):
    try:
        os.symlink(str(target), str(link), target_is_directory=is_dir)
    except (OSError, NotImplementedError):
        pytest.skip("symbolic links are not available")


def _assert_refused(html):
    assert SECRET not in html
    # The directive was really processed, and it reported a refusal.
    assert REFUSED in html


# --- CVE-2026-59924: include paths must stay inside the source directory ---


def test_parent_directory_traversal_is_refused(tmp_path):
    _write(tmp_path / "secret.txt", SECRET + "\n")
    main = _write(tmp_path / "docs" / "main.md", ".. include:: ../secret.txt\n")
    _assert_refused(_render(main))


def test_traversal_hidden_behind_a_subdirectory_is_refused(tmp_path):
    _write(tmp_path / "secret.txt", SECRET + "\n")
    (tmp_path / "docs" / "sub").mkdir(parents=True)
    main = _write(
        tmp_path / "docs" / "main.md", ".. include:: sub/../../secret.txt\n"
    )
    _assert_refused(_render(main))


def test_absolute_path_outside_source_dir_is_refused(tmp_path):
    secret = _write(tmp_path / "private" / "secret.txt", SECRET + "\n")
    main = _write(tmp_path / "docs" / "main.md", ".. include:: %s\n" % secret)
    _assert_refused(_render(main))


def test_sibling_directory_with_same_name_prefix_is_refused(tmp_path):
    # A plain string prefix check would accept "docs-private" for "docs".
    _write(tmp_path / "docs-private" / "secret.txt", SECRET + "\n")
    main = _write(
        tmp_path / "docs" / "main.md", ".. include:: ../docs-private/secret.txt\n"
    )
    _assert_refused(_render(main))


def test_symlinked_file_pointing_outside_is_refused(tmp_path):
    secret = _write(tmp_path / "private" / "secret.txt", SECRET + "\n")
    main = _write(tmp_path / "docs" / "main.md", ".. include:: link.txt\n")
    _symlink(tmp_path / "docs" / "link.txt", secret)
    _assert_refused(_render(main))


def test_symlinked_directory_pointing_outside_is_refused(tmp_path):
    secret = _write(tmp_path / "private" / "secret.txt", SECRET + "\n")
    main = _write(tmp_path / "docs" / "main.md", ".. include:: link/secret.txt\n")
    _symlink(tmp_path / "docs" / "link", secret.parent, is_dir=True)
    _assert_refused(_render(main))


def test_outside_markdown_file_is_refused(tmp_path):
    _write(tmp_path / "secret.md", SECRET + "\n")
    main = _write(tmp_path / "docs" / "main.md", ".. include:: ../secret.md\n")
    _assert_refused(_render(main))


def test_outside_html_file_is_refused(tmp_path):
    _write(tmp_path / "secret.html", "<p>" + SECRET + "</p>\n")
    main = _write(tmp_path / "docs" / "main.md", ".. include:: ../secret.html\n")
    _assert_refused(_render(main))


def test_traversal_from_an_included_file_is_refused(tmp_path):
    _write(tmp_path / "secret.txt", SECRET + "\n")
    _write(
        tmp_path / "docs" / "sub" / "inner.md",
        "INNERBODY\n\n.. include:: ../../secret.txt\n",
    )
    main = _write(tmp_path / "docs" / "main.md", ".. include:: sub/inner.md\n")
    html = _render(main)
    assert "INNERBODY" in html
    _assert_refused(html)


def test_traversal_with_relative_source_path_is_refused(tmp_path, monkeypatch):
    _write(tmp_path / "secret.txt", SECRET + "\n")
    _write(tmp_path / "docs" / "main.md", ".. include:: ../secret.txt\n")
    monkeypatch.chdir(tmp_path / "docs")
    _assert_refused(_render("main.md"))


def test_traversal_through_fenced_directive_is_refused(tmp_path):
    _write(tmp_path / "secret.txt", SECRET + "\n")
    main = _write(
        tmp_path / "docs" / "main.md", "```{include} ../secret.txt\n```\n"
    )
    _assert_refused(_render(main, directive_cls=FencedDirective))


def test_traversal_through_parse_with_source_file_in_env_is_refused(tmp_path):
    # The check must be in the directive, not only in Markdown.read().
    _write(tmp_path / "secret.txt", SECRET + "\n")
    text = ".. include:: ../secret.txt\n"
    main = _write(tmp_path / "docs" / "main.md", text)
    md = _markdown()
    state = md.block.state_cls()
    state.env["__file__"] = str(main)
    html, _ = md.parse(text, state)
    _assert_refused(html)


# --- CVE-2026-59927: include cycles must be detected ---


def test_two_file_cycle_is_stopped(tmp_path):
    a = _write(tmp_path / "a.md", "BODYA\n\n.. include:: b.md\n")
    _write(tmp_path / "b.md", "BODYB\n\n.. include:: a.md\n")
    html = _render(a)
    assert html.count("BODYA") == 1
    assert html.count("BODYB") == 1
    assert REFUSED in html


def test_three_file_cycle_is_stopped(tmp_path):
    a = _write(tmp_path / "a.md", "BODYA\n\n.. include:: b.md\n")
    _write(tmp_path / "b.md", "BODYB\n\n.. include:: c.md\n")
    _write(tmp_path / "c.md", "BODYC\n\n.. include:: a.md\n")
    html = _render(a)
    assert [html.count(x) for x in ("BODYA", "BODYB", "BODYC")] == [1, 1, 1]
    assert REFUSED in html


def test_cycle_that_does_not_contain_the_entry_file_is_stopped(tmp_path):
    # Comparing only with the first file would miss this cycle.
    main = _write(tmp_path / "main.md", "BODYMAIN\n\n.. include:: a.md\n")
    _write(tmp_path / "a.md", "BODYA\n\n.. include:: b.md\n")
    _write(tmp_path / "b.md", "BODYB\n\n.. include:: a.md\n")
    html = _render(main)
    assert [html.count(x) for x in ("BODYMAIN", "BODYA", "BODYB")] == [1, 1, 1]
    assert REFUSED in html


def test_cycle_after_a_finished_sibling_include_is_stopped(tmp_path):
    # Finishing the leaf include must not forget the files still being included.
    a = _write(tmp_path / "a.md", "BODYA\n\n.. include:: b.md\n")
    _write(
        tmp_path / "b.md",
        "BODYB\n\n.. include:: leaf.md\n\n.. include:: a.md\n",
    )
    _write(tmp_path / "leaf.md", "BODYLEAF\n")
    html = _render(a)
    assert [html.count(x) for x in ("BODYA", "BODYB", "BODYLEAF")] == [1, 1, 1]
    assert REFUSED in html


def test_cycle_with_unnormalized_paths_is_stopped(tmp_path):
    (tmp_path / "sub").mkdir()
    a = _write(tmp_path / "a.md", "BODYA\n\n.. include:: sub/../b.md\n")
    _write(tmp_path / "b.md", "BODYB\n\n.. include:: ./sub/../a.md\n")
    html = _render(a)
    assert html.count("BODYA") == 1
    assert html.count("BODYB") == 1
    assert REFUSED in html


def test_cycle_through_symlinked_directory_is_stopped(tmp_path):
    # Every level has a new path name, but it is always the same file.
    docs = tmp_path / "docs"
    a = _write(docs / "a.md", "BODYA\n\n.. include:: loop/a.md\n")
    _symlink(docs / "loop", docs, is_dir=True)
    html = _render(a)
    assert html.count("BODYA") == 1
    assert REFUSED in html


# --- Hardening in the same fix: included text is escaped by the renderer ---


def test_included_text_file_is_escaped_when_escape_is_enabled(tmp_path):
    _write(tmp_path / "note.txt", "<b>NOTEMARKER</b>\n")
    main = _write(tmp_path / "main.md", ".. include:: note.txt\n")
    html = _render(main, escape=True)
    assert "NOTEMARKER" in html
    assert "<b>" not in html
