import json
import subprocess
import sys

import pytest
from click.testing import CliRunner

from sierrapy import viruses
from sierrapy.commands import cli
from sierrapy.commands.options import load_commands

FASTA = ''.join('>seq%d\nACGT\n' % i for i in range(5))
CODFREQ = 'gene,position,total,codon,count\nPR,30,50,GAT,50\n'


@pytest.fixture
def run(sierra, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    load_commands(viruses.HIV1)

    def run(*args, **kwargs):
        result = CliRunner().invoke(
            cli, ['--url', sierra.url, *args], obj={}, **kwargs)
        if result.exception and not isinstance(result.exception, SystemExit):
            raise result.exception
        return result

    return run


def sierrapy(*args):
    """Run in a new process, because commands are registered globally"""
    return subprocess.run(
        [sys.executable, '-m', 'sierrapy.cmds', *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        universal_newlines=True)


def listed_commands(help_text):
    return [line.split()[0]
            for line in help_text.split('Commands:\n')[1].splitlines()]


def load(path):
    return json.loads(path.read_text())


def headers(path):
    return [seq['inputSequence']['header'] for seq in load(path)]


@pytest.mark.parametrize('args, commands', [
    (['--help'], ['fasta', 'introspection', 'mutations', 'patterns',
                  'recipe', 'seqreads']),
    (['--virus', 'HIV2', '--help'], ['fasta', 'introspection', 'recipe'])
])
def test_help_lists_commands_of_virus(args, commands):
    assert listed_commands(sierrapy(*args).stdout) == commands


def test_command_not_supported_by_virus():
    result = sierrapy('--virus', 'HIV2', 'mutations', 'PR:L24I')
    assert result.returncode == 2
    assert "No such command 'mutations'" in result.stderr


@pytest.mark.parametrize('command', ['mutations', 'patterns', 'seqreads'])
def test_virus_option_of_command(command):
    result = sierrapy(command, '--virus', 'HIV2', __file__)
    assert result.returncode == 2
    assert "Command '%s' is not supported by --virus=HIV2" % command \
        in ' '.join(result.stderr.split())


def test_no_command_prints_help(run):
    assert 'Commands:' in run().output


def test_version(sierra, run):
    sierra.results = {
        'currentVersion': lambda: {
            'text': '10.2', 'publishDate': '2026-04-26'},
        'currentProgramVersion': lambda: {
            'text': '3.5.8', 'publishDate': '2026-12-28'}
    }
    assert run('--version').output.endswith(
        '; Sierra 3.5.8 (2026-12-28); HIVdb 10.2 (2026-04-26)\n')


def test_default_url_depends_on_virus(monkeypatch):
    urls = []

    class Client:
        def __init__(self, url):
            urls.append(url)

        def get_introspection(self):
            return {}

    monkeypatch.setattr('sierrapy.commands.introspection.SierraClient', Client)
    for args in (['introspection'],
                 ['introspection', '--virus', 'HIV2'],
                 ['--virus', 'SARS2', 'introspection'],
                 ['introspection', '--url', 'http://localhost/']):
        assert CliRunner().invoke(cli, args, obj={}).exit_code == 0
    assert urls == [
        'https://hivdb.stanford.edu/graphql',
        'https://hivdb.stanford.edu/hiv2/graphql',
        'https://covdb.stanford.edu/sierra-sars2/graphql',
        'http://localhost/'
    ]


def test_introspection(run):
    result = run('introspection')
    assert '__schema' in json.loads(result.output)


def test_mutations(sierra, run):
    result = run('mutations', 'PR:E35E_D', 'RT:T67-')
    assert 'drugResistance' in json.loads(result.output)
    assert sierra.variables == [{'mutations': ['PR:E35E_D', 'RT:T67-']}]


def test_mutations_with_query_and_output(run, tmp_path):
    (tmp_path / 'query.gql').write_text('__typename')
    run('mutations', 'PR:L24I', '-q', 'query.gql', '-o', 'out.json', '--ugly')
    assert (tmp_path / 'out.json').read_text() == \
        '{"__typename": "MutationsAnalysis"}'


def test_fasta_sharding(sierra, run, tmp_path):
    (tmp_path / 'in.fasta').write_text(FASTA)
    run('fasta', 'in.fasta', '-o', 'out.json', '--sharding', '2',
        '--step', '3')
    assert sorted(path.name for path in tmp_path.glob('out*')) == [
        'out.0.json', 'out.1.json', 'out.2.json']
    assert headers(tmp_path / 'out.0.json') == ['seq0', 'seq1']
    assert headers(tmp_path / 'out.2.json') == ['seq4']
    assert [len(v['sequences']) for v in sierra.variables] == [3, 2]


def test_fasta_skip(run, tmp_path):
    (tmp_path / 'in.fasta').write_text(FASTA)
    run('fasta', 'in.fasta', '-o', 'out.json', '--sharding', '2',
        '--skip', '2', '--total', '5')
    # the numbers of the files continue after the skipped sequences
    assert headers(tmp_path / 'out.1.json') == ['seq2', 'seq3']
    assert headers(tmp_path / 'out.2.json') == ['seq4']
    assert not (tmp_path / 'out.0.json').exists()


def test_fasta_no_sharding_with_query(run, tmp_path):
    (tmp_path / 'in.fasta').write_text(FASTA)
    (tmp_path / 'query.gql').write_text('inputSequence { header }')
    run('fasta', 'in.fasta', '-o', 'out.json', '--no-sharding', '--ugly',
        '-q', 'query.gql')
    text = (tmp_path / 'out.json').read_text()
    assert text.startswith('[{"inputSequence": {"header": "seq0"}}, ')
    assert len(json.loads(text)) == 5


def test_fasta_to_console(sierra, tmp_path):
    (tmp_path / 'in.fasta').write_text(FASTA)
    for options in ([], ['-o', '-'], ['--no-sharding']):
        result = subprocess.run(
            [sys.executable, '-m', 'sierrapy.cmds', '--url', sierra.url,
             'fasta', 'in.fasta', '--sharding', '2', *options],
            cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True)
        # the progress bar goes to stderr, so stdout is valid JSON
        assert [seq['inputSequence']['header']
                for seq in json.loads(result.stdout)] == [
                    'seq0', 'seq1', 'seq2', 'seq3', 'seq4']
    assert [path.name for path in tmp_path.iterdir()] == ['in.fasta']


def test_fasta_output_without_extension(run, tmp_path):
    (tmp_path / 'in.fasta').write_text(FASTA)
    run('fasta', 'in.fasta', '-o', 'result')
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        'in.fasta', 'result.0.json']


def test_fasta_folder(run, tmp_path):
    folder = tmp_path / 'folder'
    folder.mkdir()
    for name in ('a.fasta', 'b.FAS', 'c.fa', 'ignored.txt'):
        (folder / name).write_text('>%s\nACGT\n' % name)
    run('fasta', 'folder', '-o', 'out.json', '--no-sharding')
    assert sorted(headers(tmp_path / 'out.json')) == [
        'a.fasta', 'b.FAS', 'c.fa']


PATTERNS = '''\
# comment
>set1
RT:M41L + RT:M184V

PR:L24I,PR:M46L;PR:I54V PR:V82A
>set3
IN:N155H
'''


def test_patterns(sierra, run, tmp_path):
    (tmp_path / 'in.txt').write_text(PATTERNS)
    run('patterns', 'in.txt', '-o', 'out.json')
    assert sierra.variables == [{
        'patterns': [
            ['RT:M41L', 'RT:M184V'],
            ['PR:L24I', 'PR:M46L', 'PR:I54V', 'PR:V82A'],
            ['IN:N155H']
        ],
        'patternNames': ['set1', 'PR:L24I,PR:M46L;PR:I54V PR:V82A', 'set3']
    }]
    assert len(load(tmp_path / 'out.0.json')) == 3


def test_patterns_to_console(run, tmp_path):
    (tmp_path / 'in.txt').write_text(PATTERNS)
    (tmp_path / 'query.gql').write_text('name')
    result = run('patterns', 'in.txt', '-q', 'query.gql', '--ugly')
    assert '{"name": "set1"}, ' in result.output
    assert [path.name for path in tmp_path.glob('*json')] == []


def test_patterns_options(run, tmp_path):
    (tmp_path / 'in.txt').write_text(PATTERNS)
    (tmp_path / 'query.gql').write_text('name')
    run('patterns', 'in.txt', '-o', 'out.json', '-q', 'query.gql',
        '--no-sharding', '--ugly', '--skip', '1', '--step', '1')
    assert (tmp_path / 'out.json').read_text() == (
        '[{"name": "PR:L24I,PR:M46L;PR:I54V PR:V82A"}, {"name": "set3"}]')


def test_seqreads(sierra, run, tmp_path):
    folder = tmp_path / 'folder' / 'nested'
    folder.mkdir(parents=True)
    for name in ('a.codfreq', 'b.codfreq', 'c.CODFREQ.gz', 'ignored.txt'):
        (folder / name).write_text(CODFREQ)
    run('seqreads', 'folder', '-p', '0.2', '-m', '0.01', '-d', '5', '-D', '6')
    assert sorted(path.name for path in folder.glob('*.json')) == [
        'a.report.json', 'b.report.json', 'c.report.json']
    # two files are sent at a time
    sent = [v['allSequenceReads'] for v in sierra.variables]
    assert [len(reads) for reads in sent] == [2, 1]
    assert sent[0][0]['minPrevalence'] == .2
    assert sent[0][0]['maxMixtureRate'] == .01
    assert sent[0][0]['minCodonReads'] == 5
    assert sent[0][0]['minPositionReads'] == 6
    # each report belongs to the file with the same name
    assert load(folder / 'a.report.json')['name'].endswith('a.codfreq')
    assert load(folder / 'c.report.json')['name'].endswith('c.CODFREQ.gz')


def test_seqreads_single_file_with_query(run, tmp_path):
    (tmp_path / 'a.codfreq').write_text(CODFREQ)
    (tmp_path / 'query.gql').write_text('__typename')
    run('seqreads', 'a.codfreq', '-q', 'query.gql', '--ugly')
    assert (tmp_path / 'a.report.json').read_text() == \
        '{"__typename": "SequenceReadsAnalysis"}'
