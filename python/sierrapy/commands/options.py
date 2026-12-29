import os
import re
import click  # type: ignore
from click.core import ParameterSource
from importlib import import_module
from typing import Any, Callable, List, Tuple

from .. import viruses

VIRUS_COMMANDS: Tuple[str, ...] = (
    'fasta', 'mutations', 'patterns', 'seqreads'
)


def url_option_callback(
    ctx: click.Context,
    param: click.Option,
    value: str
) -> str:
    if 'URL' in ctx.obj:
        value = ctx.obj['URL']
    elif value == '__default_url__':
        value = ctx.params['virus'].default_url
    else:
        ctx.obj['URL'] = value
    return value


def url_option(*args: Any) -> Callable:
    func: Callable = click.option(
        *args,
        default='__default_url__',
        callback=url_option_callback,
        help=(
            'URL of Sierra GraphQL Web Service.  '
            '[default: production URL varied by virus]'
        ))
    return func


def load_commands(virus: viruses.Virus) -> None:
    """Register the commands supported by the given virus"""
    for command in VIRUS_COMMANDS:
        if command in virus.supported_commands:
            import_module(f'.{command}', __package__)


def virus_option_callback(
    ctx: click.Context,
    param: click.Option,
    value: str
) -> viruses.Virus:
    virus: viruses.Virus
    is_default: bool = ctx.get_parameter_source('virus') in (
        ParameterSource.DEFAULT, ParameterSource.DEFAULT_MAP)
    if is_default and 'virus' in ctx.obj:
        # given before the command
        virus = ctx.obj['virus']
        return virus
    virus = getattr(viruses, value or 'HIV1')
    load_commands(virus)
    if (
        ctx.command.name in VIRUS_COMMANDS and
        ctx.command.name not in virus.supported_commands
    ):
        raise click.UsageError(
            f"Command '{ctx.command.name}' is not supported by "
            f"--virus={value}."
        )
    if not is_default:
        ctx.obj['virus'] = virus
    return virus


def virus_option(*args: Any) -> Callable:
    func: Callable = click.option(
        *args,
        type=click.Choice(['HIV1', 'HIV2', 'SARS2', 'HCV', 'HBV']),
        default='HIV1', show_default=True,
        is_eager=True,
        callback=virus_option_callback,
        help='Specify virus to be analyzed.')
    return func


def file_or_dir_argument(*args: Any, pattern: re.Pattern) -> Callable:

    def file_or_dir_callback(
        ctx: click.Context,
        param: click.Argument,
        value: str
    ) -> List[str]:
        if pattern.search(value):
            return [value]
        else:
            new_value: List[str] = []
            for dirpath, _, filenames in os.walk(value, followlinks=True):
                for filename in filenames:
                    if pattern.search(filename):
                        new_value.append(os.path.join(dirpath, filename))
            return new_value

    func: Callable = click.argument(
        *args,
        type=click.Path(exists=True, file_okay=True,
                        dir_okay=True, resolve_path=True),
        callback=file_or_dir_callback,
        required=True)
    return func
