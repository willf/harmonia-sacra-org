"""Cross-check the published concordance against the source lyrics."""
from collections import Counter
from html import unescape
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WordIndexTest(unittest.TestCase):
    def test_concordance(self):
        expected = Counter()
        for path in (ROOT / 'lyrics').glob('*.txt'):
            page = path.stem
            self.assertIn('id="lyrics"', (ROOT / f'{page}.html').read_text())
            for line in path.read_text().splitlines()[1:]:
                if line.strip() == '[chorus]':
                    continue
                for word in re.findall(r"[a-z]+(?:’[a-z]+)*", line.lower().replace("'", "’")):
                    expected[word, page, line.strip()] += 1

        index = (ROOT / 'word_index.html').read_text()
        entries = re.findall(r'<a href="(word_index_\w.html)#word-([^"]+)">([^<]+)</a> \((\d+)\)', index)
        actual = Counter()
        links = {}
        for path in ROOT.glob('word_index_?.html'):
            for line in path.read_text().splitlines():
                if line.startswith('<section'):
                    word = line.split('id="word-')[1].split('"')[0]
                    self.assertNotIn(word, links)
                    links[word] = path.name
                if line.startswith('  <li><span>'):
                    context, link = line.split('</span> <a href="')
                    page = link.split('.html#lyrics"')[0]
                    lyric = unescape(context.removeprefix('  <li><span>').replace('<mark>', '').replace('</mark>', ''))
                    for match in re.findall('<mark>(.*?)</mark>', context):
                        self.assertEqual(unescape(match).lower().replace("'", "’"), word)
                        actual[word, page, lyric] += 1
        self.assertEqual(expected, actual)
        counts = Counter()
        for (word, page, line), count in expected.items():
            counts[word] += count
        self.assertEqual(len(entries), len(counts))
        for path, anchor, word, count in entries:
            self.assertEqual((path, anchor, int(count)), (links[word], word, counts[word]))
