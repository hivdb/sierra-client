#! /usr/bin/env python
# -*- coding: UTF-8 -*-

import setuptools  # type: ignore

from typing import List

VERSION = '0.4.3'


# Only direct dependencies, as ranges, so that sierrapy can be installed next
# to other packages. requirements.txt has the exact versions for development.
INSTALL_REQUIRES: List[str] = [
    'click>=8.1.3,<9',
    'gql[requests]>=4.0.0,<5',
    'graphql-core>=3.2.3,<3.4',
    'more-itertools>=9.1.0',
    'requests>=2.32.4,<3',
    'tqdm>=4.66.3,<5',
    'voluptuous>=0.13.1',
]

setup_params = dict(
    name="sierrapy",
    version=VERSION,
    url="https://github.com/hivdb/sierra-client/tree/master/python",
    author='Philip Tzou',
    author_email="philiptz@stanford.edu",
    description='A Client of HIVdb Sierra GraphQL Webservice.',
    packages=['sierrapy',
              'sierrapy/fragments',
              'sierrapy/recipes',
              'sierrapy/commands',
              'sierrapy/viruses'],
    install_requires=INSTALL_REQUIRES,
    python_requires='>=3.8.1',
    include_package_data=True,
    entry_points={'console_scripts': [
        'sierrapy = sierrapy.cmds:main',
    ]},
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: Developers',
        'Intended Audience :: Science/Research',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
        'Programming Language :: Python',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'Programming Language :: Python :: 3.14',
        'Topic :: Scientific/Engineering :: Bio-Informatics'],
    # test_suite="nose.collector",
    zip_safe=True)

if __name__ == '__main__':
    setuptools.setup(**setup_params)
