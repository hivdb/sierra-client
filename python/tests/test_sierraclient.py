import pytest
from gql import gql
from gql.transport.exceptions import (
    TransportQueryError,
    TransportServerError
)
from graphql import GraphQLError, parse
from requests.exceptions import ConnectionError

from sierrapy import SierraClient, __version__

SEQUENCES = [{'header': 'seq%d' % i, 'sequence': 'ACGT'} for i in range(5)]
SEQ_QUERY = 'inputSequence { header }'
READS = [{
    'name': 'reads%d' % i,
    'strain': 'HIV1',
    'allReads': [{
        'gene': 'PR',
        'position': 30,
        'totalReads': 10,
        'allCodonReads': [{'codon': 'GAT', 'reads': 10}]
    }]
} for i in range(3)]


@pytest.fixture
def client(sierra):
    return SierraClient(sierra.url)


def headers(results):
    return [res['inputSequence']['header'] for res in results]


def test_default_url():
    assert SierraClient().url == 'https://hivdb.stanford.edu/graphql'


def test_user_agent(sierra, client):
    client.current_version()
    assert sierra.requests[0][0]['User-Agent'] == \
        'sierra-client (python)/' + __version__


def test_sequence_analysis_sends_batches(sierra, client):
    results = client.sequence_analysis(SEQUENCES, SEQ_QUERY, step=2)
    assert headers(results) == ['seq0', 'seq1', 'seq2', 'seq3', 'seq4']
    assert [v['sequences'] for v in sierra.variables] == [
        SEQUENCES[:2], SEQUENCES[2:4], SEQUENCES[4:]]


def test_iter_sequence_analysis_is_lazy(sierra, client):
    results = client.iter_sequence_analysis(iter(SEQUENCES), SEQ_QUERY, 1)
    assert sierra.requests == []
    assert headers([next(results), next(results)]) == ['seq0', 'seq1']
    assert len(sierra.requests) == 2


def test_pattern_analysis_sends_batches(sierra, client):
    patterns = [('a', ['RT:M41L']), ('b', ['PR:L24I', 'PR:M46L']), ('c', [])]
    results = client.pattern_analysis(iter(patterns), 'name', step=2)
    assert results == [{'name': 'a'}, {'name': 'b'}, {'name': 'c'}]
    assert sierra.variables == [
        {
            'patterns': [['RT:M41L'], ['PR:L24I', 'PR:M46L']],
            'patternNames': ['a', 'b']
        },
        {'patterns': [[]], 'patternNames': ['c']}
    ]


@pytest.mark.parametrize('name', ['custom_algorithms', 'customAlgorithms'])
def test_pattern_analysis_with_algorithms(sierra, client, name):
    custom = [{'name': 'custom', 'xml': '<ALGORITHM/>'}]
    client.pattern_analysis(
        iter([('a', ['RT:M41L'])]),
        '''algorithmComparison(
            algorithms: $algorithms, customAlgorithms: $customAlgorithms
        ) { __typename }''',
        algorithms=['HIVDB_9_0'],
        **{name: custom})
    assert sierra.variables[0]['algorithms'] == ['HIVDB_9_0']
    assert sierra.variables[0]['customAlgorithms'] == custom


def test_sequence_reads_analysis_sends_batches(sierra, client):
    results = client.sequence_reads_analysis(READS, 'name', step=2)
    assert [res['name'] for res in results] == ['reads0', 'reads1', 'reads2']
    assert [v['allSequenceReads'] for v in sierra.variables] == [
        READS[:2], READS[2:]]
    assert len(READS) == 3


def test_mutations_analysis(sierra, client):
    result = client.mutations_analysis(
        ['RT:M41L'], 'validationResults { message }')
    assert result == {'validationResults': [{'message': 'text'}]}
    assert sierra.variables == [{'mutations': ['RT:M41L']}]


def test_current_version(sierra, client):
    sierra.results = {
        'currentVersion': lambda: {
            'text': 'HIVDB_10.2', 'publishDate': '2026-04-26'},
        'currentProgramVersion': lambda: {
            'text': '3.5.8', 'publishDate': '2026-12-28'}
    }
    assert client.current_version() == (
        {'text': 'HIVDB_10.2', 'publishDate': '2026-04-26'},
        {'text': '3.5.8', 'publishDate': '2026-12-28'}
    )


@pytest.mark.parametrize('parser', [gql, parse])
def test_execute(client, parser):
    """Both gql.gql and graphql.parse make documents"""
    document = parser(
        'query($m: [String]!) {'
        ' mutationsAnalysis(mutations: $m) { __typename } }')
    assert client.execute(document, {'m': ['RT:M41L']}) == {
        'mutationsAnalysis': {'__typename': 'MutationsAnalysis'}}


def test_get_introspection(client):
    schema = client.get_introspection()['__schema']
    assert 'SequenceAnalysis' in [type_['name'] for type_ in schema['types']]
    assert client.get_introspection()['__schema'] is schema


@pytest.mark.parametrize('progress, expected', [
    (['auto'], True),
    (['auto', 'auto'], False),
    ([True, False], False),
    ([True, True], True)
])
def test_toggle_progress(client, capsys, progress, expected):
    for flag in progress:
        client.toggle_progress(flag)
    client.sequence_analysis(SEQUENCES, SEQ_QUERY)
    client.pattern_analysis(iter([('a', [])]), 'name')
    client.sequence_reads_analysis(READS, 'name')
    assert ('it/s' in capsys.readouterr().err) is expected


def test_unknown_field_is_rejected_locally(sierra, client):
    with pytest.raises(GraphQLError, match="Cannot query field 'nope'"):
        client.mutations_analysis([], 'nope')
    assert sierra.requests == []


def test_graphql_error(sierra, client):
    sierra.failure = 400, '{"errors": [{"message": "Bad mutation"}]}'
    with pytest.raises(TransportQueryError, match='Bad mutation'):
        client.mutations_analysis(['XX:foo'], '__typename')


def test_server_error(sierra, client):
    sierra.failure = 502, 'Bad gateway'
    with pytest.raises(TransportServerError, match='502'):
        client.current_version()


def test_connection_error_of_requests_is_kept():
    # nothing listens on the discard port
    with pytest.raises(ConnectionError):
        SierraClient('http://127.0.0.1:9/').current_version()
