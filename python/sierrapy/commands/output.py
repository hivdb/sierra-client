import os
import json
import click  # type: ignore
from typing import Any, Dict, Iterator, Optional, TextIO
from more_itertools import chunked


def dump_results(
    results: Iterator[Dict[str, Any]],
    output: str,
    sharding: Optional[int],
    idx_offset: int,
    ugly: bool
) -> None:
    """Write the results to the console or to JSON files

    :param results: the results, each of which can be written as JSON
    :param output: path of the JSON file, or `-` for the console
    :param sharding: number of results per file, or `None` for a single file;
                     the console always gets all results in one list
    :param idx_offset: number of the first file if sharding is used
    :param ugly: write compact JSON
    """
    fp: TextIO
    ext: str
    indent: Optional[int] = None if ugly else 2
    if output == '-':
        click.echo(json.dumps(list(results), indent=indent))
    elif sharding is None:
        with open(output, 'w') as fp:
            json.dump(list(results), fp, indent=indent)
    else:
        output, ext = os.path.splitext(output)
        for idx, partial in enumerate(chunked(results, sharding)):
            with open('{}.{}{}'.format(
                output, idx + idx_offset, ext or '.json'
            ), 'w') as fp:
                json.dump(partial, fp, indent=indent)
