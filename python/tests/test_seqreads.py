import gzip

import pytest

from sierrapy import viruses
from sierrapy.commands.seqreads import parse_seqreads

CODFREQ = '''\
# --- untranslated regions begin ---
# 5'UTR 1..3: ACG
# not a region
# --- untranslated regions end ---
gene,position,total,codon,count
RT,41,100,atg,60
RT,41,100,TTG,40
protease,30,50,GAT,50,extra column
'''


def parse(path, virus=viruses.HIV1):
    return parse_seqreads(str(path), virus, .1, .01, 2, 3)


def write_rows(path, *rows):
    path.write_text('gene,position,total,codon,count\n' + '\n'.join(rows))
    return path


def test_parse(tmp_path):
    path = tmp_path / 'sample.codfreq'
    path.write_text(CODFREQ)
    assert parse(path) == {
        'name': str(path),
        'strain': 'HIV1',
        # sorted by gene and position
        'allReads': [
            {
                'gene': 'PR',
                'position': 30,
                'totalReads': 50,
                'allCodonReads': [{'codon': 'GAT', 'reads': 50}]
            },
            {
                'gene': 'RT',
                'position': 41,
                'totalReads': 100,
                'allCodonReads': [
                    {'codon': 'ATG', 'reads': 60},
                    {'codon': 'TTG', 'reads': 40}
                ]
            }
        ],
        'untranslatedRegions': [{
            'name': "5'UTR", 'refStart': 1, 'refEnd': 3, 'consensus': 'ACG'
        }],
        'minPrevalence': .1,
        'maxMixtureRate': .01,
        'minCodonReads': 2,
        'minPositionReads': 3
    }


@pytest.mark.parametrize('encode', [
    pytest.param(gzip.compress, id='gzip'),
    pytest.param(lambda data: b'\xef\xbb\xbf' + data, id='byte order mark'),
    pytest.param(lambda data: data.replace(b',', b'\t'), id='tabs'),
    pytest.param(lambda data: data.replace(b'\n', b'\r\n'), id='CRLF')
])
def test_file_formats(tmp_path, encode):
    path = tmp_path / 'sample.codfreq'
    path.write_text(CODFREQ)
    expected = parse(path)
    path.write_bytes(encode(CODFREQ.encode()))
    assert parse(path) == expected


@pytest.mark.parametrize('row', [
    'RT,41,100,ATG',
    'RT,x,100,ATG,60',
    'RT,-1,100,ATG,60',
    'spike,41,100,ATG,60',
    'RT,41,x,ATG,60',
    'RT,41,0,ATG,60',
    'RT,41,100,AT,60',
    'RT,41,100,ATG,x',
    'RT,41,100,ATG,0'
])
def test_invalid_rows_are_skipped(tmp_path, row):
    path = write_rows(tmp_path / 'a.codfreq', row, 'PR,30,50,GAT,50')
    assert [(pos['gene'], pos['position'])
            for pos in parse(path)['allReads']] == [('PR', 30)]


def test_deletions_and_insertions_are_kept(tmp_path):
    path = write_rows(
        tmp_path / 'a.codfreq', 'RT,69,9,---,4', 'RT,69,9,ACTAGT,5')
    assert parse(path)['allReads'][0]['allCodonReads'] == [
        {'codon': '---', 'reads': 4}, {'codon': 'ACTAGT', 'reads': 5}]


def test_pol_positions_are_converted(tmp_path):
    path = write_rows(
        tmp_path / 'a.codfreq',
        'pol,100,9,CCT,9', 'pol,99,9,CTT,9', 'pol,953,9,CTT,9')
    reads = parse(path, viruses.HIV2)
    assert reads['strain'] == 'HIV2A'
    assert [(pos['gene'], pos['position'])
            for pos in reads['allReads']] == [('PR', 99), ('RT', 1)]
