"""A local GraphQL server with the schemas of Sierra 3.5.8.

Queries are validated and executed against the real schema of each virus. Every
field has a made-up value of the right type, except those set in
`FakeSierra.results`.
"""
import json
import threading
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from graphql import (
    build_schema,
    get_named_type,
    get_nullable_type,
    graphql_sync,
    is_enum_type,
    is_list_type,
    is_object_type
)

SCHEMA_DIR = Path(__file__).parent / 'schemas'
SCALARS = {
    'Boolean': True,
    'Char': 'A',
    'Date': '2026-12-28',
    'Float': 0.5,
    'Int': 1,
    'Long': 1,
    'String': 'text'
}


@lru_cache(maxsize=None)
def load_schema(name):
    return build_schema((SCHEMA_DIR / (name + '.graphql')).read_text())


def make_value(type_):
    type_ = get_nullable_type(type_)
    if is_list_type(type_):
        return [make_value(type_.of_type)]
    named = get_named_type(type_)
    if is_object_type(named):
        return {}
    if is_enum_type(named):
        return next(iter(named.values.values())).value
    return SCALARS[named.name]


class FakeSierra:

    def __init__(self):
        self.virus = 'hiv1'
        # root field name -> function which gets the arguments of the field
        self.results = {}
        # (status, body) to send instead of a result
        self.failure = None
        # (headers, body) of all requests, without introspection
        self.requests = []
        self.url = ''

    def resolve(self, source, info, **args):
        if source is None and info.field_name in self.results:
            return self.results[info.field_name](**args)
        if source and info.field_name in source:
            return source[info.field_name]
        return make_value(info.return_type)

    def execute(self, headers, body):
        if '__schema' not in body['query']:
            self.requests.append((headers, body))
            if self.failure:
                return self.failure
        result = graphql_sync(
            load_schema(self.virus),
            body['query'],
            variable_values=body.get('variables'),
            field_resolver=self.resolve
        )
        return (400 if result.errors else 200), json.dumps(result.formatted)

    @property
    def variables(self):
        return [body.get('variables') for _, body in self.requests]


@pytest.fixture
def sierra():
    fake = FakeSierra()

    class Handler(BaseHTTPRequestHandler):

        def do_POST(self):
            size = int(self.headers['Content-Length'])
            status, text = fake.execute(
                self.headers, json.loads(self.rfile.read(size)))
            data = text.encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, args=(0.01,))
    thread.start()
    fake.url = 'http://127.0.0.1:{}/graphql'.format(server.server_port)
    # answer with the name of each input
    fake.results = {
        'sequenceAnalysis': lambda sequences: [
            {'inputSequence': {'header': seq['header']}}
            for seq in sequences],
        'patternAnalysis': lambda patterns, patternNames=None: [
            {'name': name} for name in patternNames],
        'sequenceReadsAnalysis': lambda sequenceReads: [
            {'name': reads['name']} for reads in sequenceReads]
    }
    yield fake
    server.shutdown()
    thread.join()
    server.server_close()
