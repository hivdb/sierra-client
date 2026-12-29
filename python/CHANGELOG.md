## 0.5.0

### Check your results if you used `--virus` after the command

In 0.4.3, `sierrapy fasta --virus HIV2 ...` ignored `--virus` without a
message and analyzed the sequences as HIV-1. The same happened to every virus
and command when `--virus` was written after the command. Such results should
be created again. `sierrapy --virus HIV2 fasta ...` was not affected. Now both
ways work.

### Changed

- `sierrapy fasta` and `sierrapy patterns` print the results to the console if
  `-o` is not given, as the README always said. Before, they wrote files named
  `-.0json`, `-.1json` and so on (or `-` with `--no-sharding`).
- `-o result` creates `result.0.json`. Before, the file was named
  `result.0json`. Names with an extension, such as `-o result.json`, give the
  same files as before.
- The default query of `sierrapy fasta` for HIV-1 includes the gene CA.
- Python 3.8.1 or newer and gql 4 are required. Python 3.14 is supported.

### Added

- HBV and HCV: `sierrapy --virus HBV fasta ...`, `sierrapy --virus HCV fasta ...`.
- Type hints are included in the package.

### Fixed

- `SierraClient.sequence_reads_analysis` failed if the progress bar was off,
  and `sequence_analysis` and `pattern_analysis` failed if it was on.
- `sierrapy introspection` failed. It accepts `--url` and `--virus` now.
- `pattern_analysis` ignored `custom_algorithms` unless `algorithms` was given too.
- `NEF` and `gp09` in CodFreq files were not recognized as nef.

The versions 0.3.0 to 0.4.3 have no entries here.

## 0.2.1 (2018-01-18)
Features:
  - add support for Python 3.6

Bugfix:
  - fix broken subcommand `patterns`

## 0.2.0 (2017-11-14)
Features:
  - expose HIValg parameters in `pattern_analysis` method
  - refactor command line tool mainly by replacing `argparse` with `click`
  - new subcommand `recipe` to support customized post-process
  - new recipe `alignment` to output aligned sequences (FASTA)

Bugfix:
  - fix a bug that sequence header was accidently prepended to the sequence

## 0.1.2 (2016-12-19)

Features:
  - new subcommand `patterns` to analyze multiple lists of mutations
  - new methods `iter_pattern_analysis` and `pattern_analysis` to support
    multiple lists of mutations
  - new method `iter_sequence_analysis` available in `SierraClient`
  - by default return version object in DrugResistance object
  - adjust dependencies
  - new method `toggle_progress` in `SierraClient` to allow progress meter
    being switch on and off

## 0.1.1 (2016-09-22)

Features:
  - add support to fetch lastest HIVdb version
  - allow to query versions with `sierrapy --version`

## 0.1.0 (2016-09-21)

Features:
  - create SierraPy project
  - support to analyze HIV pol sequences in FASTA files
  - support to analyze HIV pol mutations
  - support to fetch introspection
  - a command line entry point
