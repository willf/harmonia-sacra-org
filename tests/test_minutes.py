"""Regression checks for the minutes archive and individual records.

Run with python3 -m unittest discover -s tests -v (standard library only).
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


class MinutesHTML(HTMLParser):
    """Collect link and document structure without requiring a browser."""

    def __init__(self, content):
        super().__init__()
        self.tags = []
        self.archive_links = []
        self.nav_links = []
        self.in_index = False
        self.in_nav = False
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == 'ul' and 'minutes-index' in attrs.get('class', '').split():
            self.in_index = True
        if tag == 'nav':
            self.in_nav = True
        if tag == 'a':
            if self.in_index:
                self.archive_links.append(attrs.get('href'))
            if self.in_nav:
                self.nav_links.append(attrs.get('href'))

    def handle_endtag(self, tag):
        if tag == 'ul':
            self.in_index = False
        if tag == 'nav':
            self.in_nav = False

    def attributes(self, name):
        return [attrs for tag, attrs in self.tags if tag == name]


class MinutesTest(unittest.TestCase):
    def check_viewport(self, page):
        viewports = [m.get('content') for m in page.attributes('meta')
                     if m.get('name') == 'viewport']
        self.assertEqual(viewports, ['width=device-width, initial-scale=1'])

    def test_archive_links_cover_all_records_exactly_once(self):
        archive = MinutesHTML(read('minutes.html'))
        self.check_viewport(archive)
        self.assertIn('css/minutes.css',
                      [a.get('href') for a in archive.attributes('link')])
        self.assertIn('index.html', archive.nav_links)
        self.assertTrue((ROOT / 'css/minutes.css').is_file())
        expected = {p.relative_to(ROOT).as_posix()
                    for p in (ROOT / 'minutes').glob('*.html')}
        self.assertTrue(expected)
        self.assertCountEqual(archive.archive_links, expected)
        self.assertEqual(len(archive.attributes('h1')), 1)

    def test_all_records_have_reading_layout_and_return_links(self):
        for path in sorted((ROOT / 'minutes').glob('*.html')):
            with self.subTest(record=path.name):
                page = MinutesHTML(path.read_text(encoding='utf-8'))
                self.check_viewport(page)
                self.assertEqual(page.attributes('html')[0].get('lang'), 'en')
                self.assertIn('minutes-detail',
                              page.attributes('body')[0].get('class', '').split())
                self.assertEqual(len(page.attributes('h1')), 1)
                self.assertEqual(len(page.attributes('main')), 1)
                self.assertEqual(len(page.attributes('article')), 1)
                self.assertEqual(page.nav_links, ['../minutes.html'] * 2)
                self.assertIn('../css/minutes.css',
                              [a.get('href') for a in page.attributes('link')])

    def test_archive_template_matches_published_archive(self):
        # Regenerating the archive must not revert the new link structure.
        template = read('templates/minutes_body.erb')
        published = read('minutes.html')
        self.assertEqual(
            re.search(r'<ul class="minutes-index">.*?</ul>', template, re.S)[0],
            re.search(r'<ul class="minutes-index">.*?</ul>', published, re.S)[0],
        )
        self.assertIn(template.strip(), published)

    @unittest.skipUnless(shutil.which('ruby'), 'Ruby unavailable')
    def test_head_template_only_changes_minutes_archive(self):
        # Render the actual shared ERB template for two different page types.
        code = """
require 'erb'
@title = 'Example'
@filename = ARGV.fetch(0)
puts ERB.new(File.read('templates/head.erb')).result(binding)
"""
        for filename in ('minutes.html', 'index.html'):
            with self.subTest(filename=filename):
                rendered = subprocess.check_output(
                    ['ruby', '-e', code, filename], cwd=ROOT, text=True)
                page = MinutesHTML(rendered)
                links = [a.get('href') for a in page.attributes('link')]
                if filename == 'minutes.html':
                    self.check_viewport(page)
                    self.assertIn('css/minutes.css', links)
                else:
                    self.assertNotIn('css/minutes.css', links)
                    self.assertFalse(any(m.get('name') == 'viewport'
                                         for m in page.attributes('meta')))


if __name__ == '__main__':
    unittest.main()
