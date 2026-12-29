import re

import pytest

from sierrapy import SierraClient, fragments, viruses

VIRUSES = [viruses.HIV1, viruses.HIV2, viruses.SARS2, viruses.HCV, viruses.HBV]


def run_query(client, virus, command, query):
    if command == 'fasta':
        return client.sequence_analysis(
            [{'header': 'seq', 'sequence': 'ACGT'}], query)
    if command == 'mutations':
        return client.mutations_analysis([], query)
    if command == 'patterns':
        return client.pattern_analysis(iter([('ptn', [])]), query)
    return client.sequence_reads_analysis([{
        'name': 'reads',
        'strain': virus.strain_name,
        'allReads': []
    }], query)


def test_all_viruses_are_tested():
    assert {v.virus_name for v in VIRUSES} == \
        set(viruses.__all__) - {'Virus'}


@pytest.mark.parametrize('virus, command', [
    pytest.param(virus, command, id=virus.virus_name + '-' + command)
    for virus in VIRUSES
    for command in virus.supported_commands
])
def test_default_query_fits_schema(sierra, virus, command):
    sierra.virus = virus.virus_name.lower()
    assert run_query(
        SierraClient(sierra.url), virus, command,
        virus.get_default_query(command))


def test_fragments():
    assert 'HIV1_SEQUENCE_ANALYSIS_DEFAULT' in fragments.__all__
    for name in fragments.__all__:
        assert re.search(r'\w', getattr(fragments, name)), name


@pytest.mark.parametrize('virus, synonym, gene', [
    (viruses.HIV1, 'PR', 'PR'),
    (viruses.HIV1, 'protease', 'PR'),
    (viruses.HIV1, ' Reverse Transcriptase ', 'RT'),
    (viruses.HIV1, 'integrase', 'IN'),
    (viruses.HIV1, 'capsid protein', 'CA'),
    (viruses.HIV1, 'gp8', 'env'),
    (viruses.HIV1, 'ENV', 'env'),
    (viruses.HIV1, 'NEF', 'nef'),
    (viruses.HIV1, 'gp09', 'nef'),
    (viruses.HIV1, 'spike', None),
    (viruses.HIV2, 'pol', 'POL'),
    (viruses.SARS2, 'nucleocapsid protein', 'N'),
    (viruses.SARS2, 'papain-like protease', None),
    (viruses.SARS2, 'nsp3', 'PLpro')
])
def test_synonym_to_gene_name(virus, synonym, gene):
    assert virus.synonym_to_gene_name(synonym) == gene


@pytest.mark.parametrize('virus', VIRUSES, ids=lambda v: v.virus_name)
def test_gene_names_are_their_own_synonyms(virus):
    for name, gene_def in virus.gene_defs.items():
        assert virus.synonym_to_gene_name(name) == name
        if 'synonym_pattern' in gene_def:
            assert gene_def['synonym_pattern'].match(name), name


def test_gene_index():
    assert viruses.HIV1.gene_index('PR') < viruses.HIV1.gene_index('RT')


@pytest.mark.parametrize('gene, pos, expected', [
    ('PR', 30, ('PR', 30)),
    ('POL', 1, ('PR', 1)),
    ('POL', 99, ('PR', 99)),
    ('POL', 100, ('RT', 1)),
    ('POL', 659, ('RT', 560)),
    ('POL', 660, ('IN', 1)),
    ('POL', 952, ('IN', 293)),
    ('POL', 953, (None, None))
])
def test_source_gene_to_target_gene_position(gene, pos, expected):
    assert viruses.HIV2.source_gene_to_target_gene_position(
        gene, pos) == expected
