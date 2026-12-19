import inspect
from unittest import mock

from listorm.api.records import add_column, where
from listorm.utils import argtools


def test_signature_is_cached():
    # the same callable's signature is computed once, however many rows use it
    argtools._cached_signature.cache_clear()
    rows = [{'a': n, 'b': n * 2} for n in range(100)]
    plus = lambda a, b: a + b
    with mock.patch.object(argtools.inspect, 'signature', wraps=inspect.signature) as spy:
        result = add_column(rows, c=plus)
        calls_for_plus = [c for c in spy.call_args_list if c.args[0] is plus]
    assert [r['c'] for r in result[:3]] == [0, 3, 6]
    assert len(calls_for_plus) == 1


class Unhashable:
    __hash__ = None

    def __call__(self, a):
        return a > 1


def test_unhashable_callable_still_works():
    # callables that cannot be cached fall back to inspect.signature every time
    rows = [{'a': 1}, {'a': 2}, {'a': 3}]
    assert where(rows, Unhashable()) == [{'a': 2}, {'a': 3}]
    assert argtools.signature(Unhashable()) == inspect.signature(Unhashable())
