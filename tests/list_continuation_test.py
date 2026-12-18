# Copyright IBM Corp. 2025, 2026
# SPDX-License-Identifier: Apache-2.0
"""Regression (#3): tables and paragraphs inside list items, ordered list numbering."""

from html.parser import HTMLParser

from md_to_pdf.md2html import convert

ISSUE_DOC = (
    "1. **First item.** Some outdated plugins:\n"
    "\n"
    "   | Plugin | Version |\n"
    "   |---|---|\n"
    "   | Alpha | 1.0 |\n"
    "   | Beta | 2.1 |\n"
    "\n"
    "   The full list is in the appendix.\n"
    "\n"
    "2. **Second item.**\n"
)


class _Ancestors(HTMLParser):
    """Record the open tags around each piece of text."""

    VOID = frozenset({"input", "br", "hr", "img", "meta", "link"})

    def __init__(self):
        super().__init__()
        self.stack = []
        self.texts = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack.pop() != tag:
                pass

    def handle_data(self, data):
        if data.strip():
            self.texts.append((data.strip(), list(self.stack)))


def _convert(tmp_path, text):
    md = tmp_path / "a.md"
    md.write_text(text)
    return convert(md)


def _ancestors(html, needle):
    parser = _Ancestors()
    parser.feed(html)
    for text, stack in parser.texts:
        if needle in text:
            return stack
    raise AssertionError(f"{needle!r} not found in output")


def test_table_inside_list_item_is_rendered(tmp_path):
    html = _convert(tmp_path, ISSUE_DOC)
    assert "| Plugin |" not in html
    assert html.count("<table>") == 1
    assert _ancestors(html, "Alpha") == ["ol", "li", "table", "tbody", "tr", "td"]


def test_paragraph_after_table_stays_in_list_item(tmp_path):
    html = _convert(tmp_path, ISSUE_DOC)
    assert _ancestors(html, "The full list") == ["ol", "li", "p"]


def test_ordered_list_continues_after_nested_block(tmp_path):
    html = _convert(tmp_path, ISSUE_DOC)
    assert html.count("<ol") == 1
    assert _ancestors(html, "Second item.") == ["ol", "li", "strong"]


def test_interrupted_ordered_list_keeps_its_number(tmp_path):
    html = _convert(tmp_path, "1. One\n2. Two\n\n```\ncode\n```\n\n3. Three\n")
    assert '<ol start="3">' in html
    assert html.count("<ol>") == 1


def test_list_starting_at_one_has_no_start_attribute(tmp_path):
    html = _convert(tmp_path, "1. One\n2. Two\n")
    assert "<ol>" in html
    assert "start=" not in html


def test_table_with_trailing_whitespace_is_rendered(tmp_path):
    html = _convert(tmp_path, "| A | B |  \n|---|---| \n| 1 | 2 |\t\n")
    assert "<table>" in html
    assert _ancestors(html, "2") == ["table", "tbody", "tr", "td"]


def test_code_block_inside_list_item(tmp_path):
    html = _convert(tmp_path, "- Run:\n\n  ```\n  make test\n  ```\n\n- Done\n")
    assert html.count("<ul>") == 1
    assert _ancestors(html, "make test") == ["ul", "li", "pre", "code"]


def test_unindented_text_after_blank_line_ends_list(tmp_path):
    html = _convert(tmp_path, "- a\n- b\n\nAfter the list.\n")
    assert _ancestors(html, "After the list.") == ["p"]


def test_nested_lists_close_their_items(tmp_path):
    html = _convert(tmp_path, "- a\n  - b\n- c\n")
    assert _ancestors(html, "b") == ["ul", "li", "ul", "li"]
    assert _ancestors(html, "c") == ["ul", "li"]
