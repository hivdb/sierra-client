from io import StringIO

from sierrapy import fastareader


def load(text):
    return [(seq['header'], seq['sequence'])
            for seq in fastareader.load(StringIO(text))]


def test_load():
    assert load(
        '>seq1 some description \n'
        'acgt\n'
        '# comment\n'
        '\n'
        'NNN---\n'
        '>seq2\r\n'
        'ryk\r\n'
    ) == [('seq1 some description', 'ACGTNNN---'), ('seq2', 'RYK')]


def test_load_skips_incomplete_records():
    assert load('') == []
    assert load('ACGT\n') == []
    assert load('>empty\n>seq\nA\n>empty at end\n') == [('seq', 'A')]


def test_load_drops_non_ascii_letters():
    assert load('>s\u00e9q\nAC\u00a0GT\n') == [('s\u00e9q', 'ACGT')]
