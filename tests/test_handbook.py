"""Validate handbook source rows and the generated Radnor/Horton entries.

Run from the repository root: python3 -m unittest discover -s tests -v
The optional Ruby check exercises the real generator without writing any HTML.
"""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HORTON_ROW = ('<li><a href="322b.html">Horton</a> <a href="322b.html">322b</a>'
              '&nbsp;&nbsp;&nbsp;(Lord we come before thee now...)</li>')
INDEX_FRAGMENTS = {
    'title': HORTON_ROW,
    'alt_title': HORTON_ROW,
    'first_line': ('<li><a href="322b.html">Lord we come before thee now</a> '
                   '(<a href="322b.html">Horton</a> <a href="322b.html">322b</a>)</li>'),
    'page': ('<li> <a href="322b.html">322b</a> <a href="322b.html">Horton</a>'
             '&nbsp;&nbsp;&nbsp;(Lord we come before thee now...)</li>'),
    'author': '<li>Hammond, William\n<ul>\n' + HORTON_ROW + '\n</ul>',
    'composer': '<li>Wartensee, Xaver Schnyder von\n<ul>\n' + HORTON_ROW + '\n</ul>',
    'meter': HORTON_ROW,
    'incipit': '<li><a href="322b.html">SDMDDLS SFRMDLSTLS</a>\n' + HORTON_ROW[4:],
}


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


class HandbookTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [line.split('\t') for line in read('data/handbook.txt').splitlines()
                    if line.strip()]
        cls.tunes = [dict((el.tag, (el.text or '').strip()) for el in tune)
                     for tune in ET.parse(ROOT / 'data/handbook.xml').findall('tune')]

    def test_no_overflow_into_another_record(self):
        # Legacy rows sometimes omit the final empty field or have extra
        # empty spreadsheet columns. Reject nonblank overflow, not padding.
        for number, row in enumerate(self.rows, 1):
            with self.subTest(line=number, page=row[0]):
                self.assertGreaterEqual(len(row), 11)
                self.assertFalse(any(field.strip() for field in row[12:]))

    def test_tsv_and_xml_have_same_page_title_sequence(self):
        # Use ordered pairs rather than unique pages: the legacy handbook
        # already has two distinct records for 206.
        self.assertEqual([(row[0], row[1]) for row in self.rows],
                         [(t['Page'], t['Tune']) for t in self.tunes])

    def test_radnor_and_horton_records(self):
        expected = {
            '322t': ('Radnor', 'L.M. 8,8,8,8.', '', ''),
            '322b': ('Horton', '7,7,7,7.', 'Wartensee, Xaver Schnyder von',
                     'Hammond, William'),
        }
        for page, (name, metre, composer, author) in expected.items():
            with self.subTest(page=page):
                rows = [r for r in self.rows if r[0] == page]
                records = [t for t in self.tunes if t['Page'] == page]
                self.assertEqual(len(rows), 1)
                self.assertEqual(len(records), 1)
                row, tune = rows[0], records[0]
                self.assertEqual(len(row), 12)
                self.assertEqual((row[1], row[2], row[6], row[9]),
                                 (name, metre, composer, author))
                for col, tag in [(1, 'Tune'), (2, 'Metre'), (3, 'Doremi'),
                                 (4, 'Firstline'), (5, 'AltName'),
                                 (6, 'Composer'), (9, 'Author')]:
                    self.assertEqual(row[col], tune[tag])
                if page == '322b':
                    self.assertEqual((tune['ComposerDate'], tune['AuthorDate']),
                                     ('1867', '1745'))
                    self.assertIn('12th ed., 1867.', tune['ComposerNotes'])
                    self.assertIn('Psalms and Hymns, 1745.', tune['AuthorNotes'])
                else:
                    self.assertEqual(tune['AuthorDate'], '')
                    self.assertEqual(tune['AuthorNotes'], '')
                    self.assertNotIn('322b', tune['ComposerNotes'])

    def check_indexes(self, indexes):
        for name, fragment in INDEX_FRAGMENTS.items():
            with self.subTest(index=name):
                self.assertEqual(indexes[name].count(fragment), 1)
                self.assertEqual(indexes[name].count('>Horton</a>'), 1)
        author = indexes['author']
        self.assertNotIn('<li>Horton\n', author)
        self.assertNotIn('href="322t.html"', author)
        # Verify correct grouping and placement, not just presence.
        self.assertRegex(indexes['meter'],
                         r'(?s)<li>7,7,7,7\.\n<ul>\n(?:(?!</ul>).)*?' +
                         re.escape(HORTON_ROW))
        self.assertIn('href="322b.html"', indexes['page'])
        self.assertLess(indexes['page'].index('href="322t.html"'),
                        indexes['page'].index('href="322b.html"'))
        self.assertLess(indexes['page'].index('href="322b.html"'),
                        indexes['page'].index('href="323.html"'))
        for name in ('title', 'alt_title'):
            self.assertLess(indexes[name].index('>Homeward Bound</a>'),
                            indexes[name].index('>Horton</a>'))
            self.assertLess(indexes[name].index('>Horton</a>'),
                            indexes[name].index('>Hosanna</a>'))

    def test_checked_in_indexes(self):
        self.check_indexes({name: read(name + '_index.html')
                            for name in INDEX_FRAGMENTS})

    def test_tune_pages_and_navigation(self):
        self.assertTrue((ROOT / '322b.html').is_file(), 'Missing Horton tune page')
        radnor, horton, following = [read(p + '.html') for p in ('322t', '322b', '323')]
        self.assertIn('<title>Radnor</title>', radnor)
        self.assertNotIn('Text: Horton', radnor)
        self.assertIn('<title>Horton</title>', horton)
        self.assertIn('Tune: Xaver Schnyder von Wartensee. Text: William Hammond. '
                      'Harmonia Sacra, page 322b.', horton)
        for page, href, label in [
            (radnor, '322b.html', 'Next Tune'),
            (horton, '322t.html', 'Previous Tune'),
            (horton, '323.html', 'Next Tune'),
            (following, '322b.html', 'Previous Tune'),
        ]:
            self.assertIn(f'href="{href}">{label}</a>', page)
        for asset in ('hs_4_pdf/322b.pdf', 'hs_7_pdf/322b.pdf', 'midis/322b.MID',
                      'mp3s/322b.mp3', 'hs_tune_images/322b.png'):
            self.assertIn(f'"{asset}"', horton)
            # Full checkout: verify the asset actually exists. A source-only
            # snapshot (used for offline review) still checks the exact URLs.
            if (ROOT / asset).parent.is_dir():
                self.assertTrue((ROOT / asset).is_file(), asset)

    @unittest.skipUnless(shutil.which('ruby'), 'Ruby unavailable; generator smoke test skipped')
    def test_actual_ruby_generator(self):
        # Run the actual Rakefile's index and page classes in memory.
        # No rake site invocation, no file writes, no publishing.
        code = r"""
require 'json'
require 'stringio'
require 'rake'
extend Rake::DSL
load './Rakefile'
classes = {'title' => TitleIndexPage, 'alt_title' => AltTitleIndexPage,
           'first_line' => FirstIndexPage, 'page' => PageNumberIndexPage,
           'author' => AuthorIndexPage, 'composer' => ComposerIndexPage,
           'meter' => MetreIndexPage, 'incipit' => IncipitIndexPage}
indexes = classes.transform_values do |klass|
  page = klass.new
  out = StringIO.new
  page.instance_variable_set(:@out, out)
  page.gen_body
  out.string
end
pages = {}
%w[322t 322b 323].each do |number|
  i = $tunes.index { |t| t['page'] == number }
  next unless i
  p = TunePage.new($tunes[i], $tunes, i)
  pages[number] = [p.title, p.subtitle, p.prev_page, p.next_page]
end
puts JSON.generate({'indexes' => indexes, 'pages' => pages})
"""
        output = subprocess.run(['ruby', '-e', code], cwd=ROOT, check=True,
                                capture_output=True, text=True)
        result = json.loads(output.stdout)
        self.check_indexes(result['indexes'])
        self.assertEqual(result['pages']['322t'][3], '322b.html')
        self.assertEqual(result['pages']['322b'], [
            'Horton',
            'Tune: Xaver Schnyder von Wartensee. Text: William Hammond. '
            'Harmonia Sacra, page 322b.',
            '322t.html', '323.html',
        ])
        self.assertEqual(result['pages']['323'][2], '322b.html')


if __name__ == '__main__':
    unittest.main()
