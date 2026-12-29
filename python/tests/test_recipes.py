import json

import pytest
from click.testing import CliRunner

from sierrapy.commands import cli


def gene_seq(gene, first_aa, last_aa, nas, mutations=(), lines=None):
    positions, codons = lines or ([], [])
    return {
        'gene': {'name': gene},
        'firstAA': first_aa,
        'lastAA': last_aa,
        'alignedNAs': nas,
        'prettyPairwise': {
            'positionLine': positions,
            'alignedNAsLine': codons
        },
        'mutations': [
            {'consensus': cons, 'position': pos, 'AAs': aas}
            for cons, pos, aas in mutations
        ]
    }


RESULT = [
    {
        'inputSequence': {'header': 'seq1'},
        'alignedGeneSequences': [
            gene_seq(
                'PR', 2, 3, 'CAAATC',
                [('L', 24, 'I'), ('T', 67, '-')],
                # an inserted codon and an insertion of one nucleotide
                ([' 2 ', '   ', ' 3 ', '   '], ['CAA', 'GGG', 'ATC', 'A  '])
            ),
            gene_seq('CA', 1, 1, 'CCT', [('P', 1, 'L')])
        ]
    },
    {'inputSequence': {'header': 'seq2'}, 'alignedGeneSequences': []}
]


def run(*args, data=RESULT):
    return CliRunner().invoke(
        cli, ['recipe', *args], obj={}, input=json.dumps(data))


@pytest.mark.parametrize('gap_handling, pr_seq', [
    ('hxb2strip', 'CAAATC'),
    ('hxb2stripkeepins', 'CAAGGGATC')
])
def test_alignment(gap_handling, pr_seq):
    result = run('alignment', '--gap-handling', gap_handling)
    header1, seq1, header2, seq2 = result.output.splitlines()
    assert (header1, header2) == ('>seq1', '>seq2')
    # PR 2-3 of 99, then RT and IN
    assert seq1 == '.' * 3 + pr_seq + '.' * (96 + 560 + 288) * 3
    assert seq2 == '.' * (99 + 560 + 288) * 3


def test_sequencetsv():
    assert run('sequencetsv').output.splitlines() == [
        'Header\tGene\tFirstAA\tLastAA\tAlignedNAs',
        'seq1\tPR\t2\t3\tCAAATC'
    ]


def test_mutationtsv():
    assert run('mutationtsv').output.splitlines() == [
        'Header\tPR Mutations\tRT Mutations\tIN Mutations',
        'seq1\tL24I, T67Deletion\t\t',
        'seq2\t\t\t'
    ]


def test_input_and_output_files(tmp_path):
    source, target = tmp_path / 'in.json', tmp_path / 'out.tsv'
    source.write_text(json.dumps(RESULT))
    result = CliRunner().invoke(cli, [
        'recipe', '--input', str(source), '--output', str(target),
        'sequencetsv'], obj={})
    assert result.exit_code == 0
    assert 'seq1\tPR\t2\t3\tCAAATC' in target.read_text()


@pytest.mark.parametrize('recipe', [
    'alignment', 'sequencetsv', 'mutationtsv'])
def test_invalid_input(recipe):
    result = run(recipe, data=[{'inputSequence': {'header': 'seq1'}}])
    assert result.exit_code == 1
    assert 'required key not provided' in result.output
