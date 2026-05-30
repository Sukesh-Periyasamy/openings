"""Unit tests for the HTML parser module."""

import pytest
from backend.scraper.parser import parse_html


class TestParseHtml:
    """Tests for parse_html function."""

    def test_basic_html_extraction(self):
        html = "<html><body><p>Hello World</p></body></html>"
        result = parse_html(html)
        assert "Hello World" in result

    def test_strips_all_tags(self):
        html = "<div><span class='highlight'>Important</span> text</div>"
        result = parse_html(html)
        assert "<" not in result
        assert ">" not in result
        assert "Important" in result
        assert "text" in result

    def test_removes_script_elements(self):
        html = """
        <html>
        <body>
            <p>Visible content</p>
            <script>var x = 'hidden';</script>
        </body>
        </html>
        """
        result = parse_html(html)
        assert "Visible content" in result
        assert "hidden" not in result
        assert "var x" not in result

    def test_removes_style_elements(self):
        html = """
        <html>
        <head><style>.red { color: red; }</style></head>
        <body><p>Styled text</p></body>
        </html>
        """
        result = parse_html(html)
        assert "Styled text" in result
        assert "color" not in result
        assert ".red" not in result

    def test_removes_nested_scripts_and_styles(self):
        html = """
        <div>
            <script type="text/javascript">
                function doSomething() { alert('hi'); }
            </script>
            <style type="text/css">
                body { margin: 0; }
            </style>
            <p>Real content here</p>
        </div>
        """
        result = parse_html(html)
        assert "Real content here" in result
        assert "doSomething" not in result
        assert "margin" not in result

    def test_preserves_text_across_nested_tags(self):
        html = "<div><p>First</p><p>Second</p><span>Third</span></div>"
        result = parse_html(html)
        assert "First" in result
        assert "Second" in result
        assert "Third" in result

    def test_empty_html(self):
        result = parse_html("")
        assert result == ""

    def test_plain_text_input(self):
        result = parse_html("Just plain text")
        assert "Just plain text" in result

    def test_whitespace_normalization(self):
        html = "<p>  Lots   of    spaces  </p>"
        result = parse_html(html)
        # Multiple whitespace should be collapsed to single spaces
        assert result == "Lots of spaces"

    def test_complex_real_world_html(self):
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Admissions - TUM</title>
            <script src="analytics.js"></script>
            <style>nav { display: flex; }</style>
        </head>
        <body>
            <nav><a href="/">Home</a></nav>
            <main>
                <h1>M.Sc. Computer Science</h1>
                <p>Application deadline: <strong>January 15, 2025</strong></p>
                <p>IELTS requirement: 6.5</p>
            </main>
            <script>trackPageView();</script>
        </body>
        </html>
        """
        result = parse_html(html)
        assert "M.Sc. Computer Science" in result
        assert "January 15, 2025" in result
        assert "IELTS requirement: 6.5" in result
        assert "trackPageView" not in result
        assert "analytics.js" not in result
        assert "display: flex" not in result
