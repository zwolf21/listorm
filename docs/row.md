# Row functions (one dict)

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

[Home](index.md) | [Conventions](conventions.md) | **Row functions** | [Records functions](records.md) | [Listorm class](listorm-class.md) | [File I/O](io.md) | [Recipes and gotchas](recipes.md)

Functions that take one `dict` and return a new `dict` (or a list / tuple of its parts). The input dict is never changed.

Use them where you would write `row[k] = v`, `row.update(...)`, `{**a, **b}`, `row.setdefault(...)` or `{k: row[k] for k in ...}`.

| Function | Does | Instead of |
|---|---|---|
| [`askeys`](#askeys) | list the keys, minus some | `[k for k in row if k not in skip]` |
| [`asvalues`](#asvalues) | values of some keys as a tuple | `(row['a'], row['b'])` |
| [`asselect`](#asselect) | keep some keys, or drop some keys | `{k: row[k] for k in keys}` |
| [`addkeys`](#addkeys) | add or overwrite keys with constants or computed values | `row['k'] = f(row)`, `{**a, **b}` |
| [`asupdate`](#asupdate) | change values of existing keys | `row['k'] = f(row['k'])` |
| [`asdefault`](#asdefault) | add keys only where they are missing | `row.setdefault('k', v)` |
| [`asrename`](#asrename) | rename keys | `row['new'] = row.pop('old')` |
| [`asmap`](#asmap) | apply a function to values, positionally | `{k: f(v) for k, v in row.items()}` |
| [`asdiff`](#asdiff) | keys whose values differ between two dicts | |
| [`asnumformat`](#asnumformat) | convert values to number / string types by example | `int(row['k'])` with try/except |

Each has a counterpart for a list of dicts:

| One row | Records | `Listorm` method |
|---|---|---|
| `askeys` | `get_allkeys` | |
| `asvalues` | `values` | `.values` |
| `asselect` | `select`, `drop` | `.select`, `.drop_column` |
| `addkeys` | `add_column` | `.add_column` |
| `asupdate` | `update` | `.update` |
| `asdefault` | `fillmissed` (one fill value for every missing key) | `Listorm(records, fill_value=...)` |
| `asrename` | `rename` | `.rename` |
| `asnumformat` | `set_number_format` | `.set_number_type` |
| `asdiff` | `diff` | `.get_changes` |

Do not wrap one row in a list to use a records function (`[row] = update([row], ...)`); use the row function. Do not loop over a list to call a row function either; use the records function.

The examples use:

```python
>>> import listorm
>>> row = {'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None}
```

Callbacks and maps follow the rules in [Conventions](conventions.md#callbacks-receive-columns-by-parameter-name).

## `askeys`

```text
askeys(item, excludes=None) -> list
```

Returns the keys of `item` as a list, without the ones in `excludes`.

```python
>>> listorm.askeys(row)
['name', 'dept', 'age', 'city']
>>> listorm.askeys(row, excludes=['age', 'city'])
['name', 'dept']
```

## `asvalues`

```text
asvalues(item, *keys, exact=False, flat=True) -> tuple | value
```

Returns the values of `keys`, in the order the keys are given.

| Parameter | Meaning |
|---|---|
| `keys` | key names, unpacked or as one list. No keys means all keys |
| `exact` | `False` (default): keys the row does not have are skipped. `True`: raise `KeyError` |
| `flat` | `True` (default): when exactly one value is left, return it bare instead of a 1-tuple |

```python
>>> listorm.asvalues(row, 'age', 'name')
(31, 'Ann')
>>> listorm.asvalues(row, ['age', 'name'])
(31, 'Ann')
>>> listorm.asvalues(row, 'name')
'Ann'
>>> listorm.asvalues(row, 'name', flat=False)
('Ann',)
>>> listorm.asvalues(row)
('Ann', 'dev', 31, None)
```

Missing keys are skipped silently, so the tuple can be shorter than the key list. Do not unpack the result unless you pass `exact=True`.

```python
>>> listorm.asvalues(row, 'name', 'nope', 'age')
('Ann', 31)
>>> listorm.asvalues(row, 'nope')
()
>>> listorm.asvalues(row, 'name', 'nope', exact=True)
Traceback (most recent call last):
    ...
KeyError: 'nope'
```

A value that is a list is returned as it is; it is not flattened.

## `asselect`

```text
asselect(item, *keys, excludes=None, strict=False) -> dict
```

Returns a new dict with only `keys`, in the order the keys are given. With only `excludes`, returns everything except those keys.

| Parameter | Meaning |
|---|---|
| `keys` | keys to keep, unpacked or as one list. No keys means all keys |
| `excludes` | keys to leave out |
| `strict` | `False` (default): keys the row does not have are left out silently. `True`: raise `KeyError`. **New in 1.3.7** |

```python
>>> listorm.asselect(row, 'age', 'name')
{'age': 31, 'name': 'Ann'}
>>> listorm.asselect(row, excludes=['age', 'city'])
{'name': 'Ann', 'dept': 'dev'}
>>> listorm.asselect(row)                 # a shallow copy
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None}
```

A missing key is **not** filled with `None`; it is absent from the result. Use `strict=True` to catch typos, or [`asdefault`](#asdefault) first to guarantee the keys.

```python
>>> listorm.asselect(row, 'age', 'nope')
{'age': 31}
>>> listorm.asselect(row, 'age', 'nope', strict=True)
Traceback (most recent call last):
    ...
KeyError: "no such keys: ['nope']"
```

`asselect(row, COLUMNS)` is the usual last step when building a row: it fixes both the set of keys and their order.

## `addkeys`

```text
addkeys(item, **keymap) -> dict
addkeys(item, keymap={...}) -> dict
```

Returns a copy of `item` with the given keys added. A key that already exists is overwritten and keeps its position. New keys go to the end.

Each map value is a constant, a [value callback](conventions.md#value-callbacks), or a lookup dict.

```python
>>> listorm.addkeys(row, team='core', tags=[], active=False)
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None, 'team': 'core', 'tags': [], 'active': False}
>>> listorm.addkeys(row, label=lambda name, dept: f'{name}@{dept}')
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None, 'label': 'Ann@dev'}
>>> listorm.addkeys(row, age=40)
{'name': 'Ann', 'dept': 'dev', 'age': 40, 'city': None}
```

Merging two dicts, the second winning on shared keys:

```python
>>> extra = {'city': 'Oslo', 'team': 'core'}
>>> listorm.addkeys(row, **extra)
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'team': 'core'}
```

Notes:

- Callbacks receive columns of `item` (the first argument) only, as it was before the call. They do not see other keys added in the same call.
- A callback whose parameter names match no column falls back to `callback(item[key])`. For a new key that raises `KeyError`. See [Value callbacks](conventions.md#value-callbacks).
- A `dict` value is a lookup table, not a value. For a new key it raises `KeyError`. To store a dict, put it in the first argument:

  ```python
  >>> listorm.addkeys({'meta': {'source': 'hr'}}, **row)
  {'meta': {'source': 'hr'}, 'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None}
  ```

- Keys named `item` or `keymap` cannot be passed as keyword arguments. Use `keymap={...}`.
- Passing the same key twice (`addkeys(row, **a, **b)` with a shared key) is a Python `TypeError`. That is useful when the two sources must not overlap.

## `asupdate`

```text
asupdate(item, **updatemap) -> dict
asupdate(item, updatemap={...}) -> dict
```

Returns a copy of `item` with the values of **existing** keys changed. Keys that `item` does not have are ignored; `asupdate` never creates a key.

Each map value is a constant, a [value callback](conventions.md#value-callbacks), or a lookup dict.

```python
>>> listorm.asupdate(row, age=40)
{'name': 'Ann', 'dept': 'dev', 'age': 40, 'city': None}
>>> listorm.asupdate(row, name=str.upper, age=float)
{'name': 'ANN', 'dept': 'dev', 'age': 31.0, 'city': None}
>>> listorm.asupdate(row, name=lambda name, dept: f'{name}@{dept}')
{'name': 'Ann@dev', 'dept': 'dev', 'age': 31, 'city': None}
>>> listorm.asupdate(row, dept={'dev': 'Development', 'ops': 'Operations'})
{'name': 'Ann', 'dept': 'Development', 'age': 31, 'city': None}
```

A callback with one parameter whose name is not a column receives the current value of the key being updated. The callback is called even when that value is `None` or `0`.

```python
>>> listorm.asupdate(row, city=lambda value: value or 'unknown')
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'unknown'}
```

Notes:

- **A falsy map value is ignored**: `asupdate(row, age=0)`, `name=''`, `city=None`, `tags=[]` change nothing. Use [`addkeys`](#addkeys) to set such a value.

  ```python
  >>> listorm.asupdate(row, age=0, name='')
  {'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None}
  ```

- A key the row does not have is skipped without an error:

  ```python
  >>> listorm.asupdate(row, nope=1)
  {'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None}
  ```

- A lookup dict keeps the current value when it is not in the dict.
- If a callback parameter is named like another column, it receives that column. Name the parameters of shared cleaner functions `value`, not `name` or `title`.
- All callbacks see the row as it was before the call.
- The dict form must be passed by keyword: `asupdate(row, updatemap={...})`.

## `asdefault`

```text
asdefault(item, **defaultmap) -> dict
asdefault(item, defaultmap={...}) -> dict
```

Returns a copy of `item` with the given keys added **only where they are missing**. A key that exists is left alone, even when its value is `None`.

```python
>>> listorm.asdefault(row, city='Oslo', country='NO')      # city exists (None), so it stays
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None, 'country': 'NO'}
>>> listorm.asdefault({'b': 1}, defaultmap={'a': 0, 'b': 0, 'c': []})
{'b': 1, 'a': 0, 'c': []}
```

A default can be a value callback. It reads the existing columns.

```python
>>> listorm.asdefault(row, senior=lambda age: age > 30)
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None, 'senior': True}
```

Notes:

- Missing keys are appended in the order of `defaultmap`. Follow with [`asselect`](#asselect) to fix the final order.
- A `dict` default is read as a lookup table and raises `KeyError`, as in `addkeys`.
- A common pattern is one "empty row" template, so that every row has every column:

  ```python
  >>> COLUMNS = ['id', 'title', 'tags', 'price']
  >>> EMPTY = listorm.addkeys(dict.fromkeys(COLUMNS), tags=[])
  >>> EMPTY
  {'id': None, 'title': None, 'tags': [], 'price': None}
  >>> listorm.asselect(listorm.asdefault({'title': 'Lamp', 'id': 7}, defaultmap=EMPTY), COLUMNS)
  {'id': 7, 'title': 'Lamp', 'tags': [], 'price': None}
  ```

  The list in `EMPTY` is shared by every row that takes the default. Do not mutate it in place.

## `asrename`

```text
asrename(item, **renamemap) -> dict
asrename(item, renamemap={...}) -> dict
```

Returns a copy with keys renamed, `old=new`. Key order is kept. Names not in the row are ignored.

```python
>>> listorm.asrename(row, name='who', city='town')
{'who': 'Ann', 'dept': 'dev', 'age': 31, 'town': None}
>>> listorm.asrename(row, renamemap={'name': 'full name'})
{'full name': 'Ann', 'dept': 'dev', 'age': 31, 'city': None}
```

Renaming to a name that already exists loses one of the two values (the later key wins):

```python
>>> listorm.asrename(row, name='dept')
{'dept': 'dev', 'age': 31, 'city': None}
```

## `asmap`

```text
asmap(item, **keymap) -> dict
asmap(item, keymap={...}) -> dict
```

Returns a copy with a function applied to the values of the named keys. Unlike the other functions, the callback is **positional**: one parameter receives the value, two parameters receive `(value, row)`. Parameter names do not matter.

```python
>>> listorm.asmap(row, name=lambda v: v.upper())
{'name': 'ANN', 'dept': 'dev', 'age': 31, 'city': None}
>>> listorm.asmap(row, name=lambda v, r: f"{v}/{r['dept']}")
{'name': 'Ann/dev', 'dept': 'dev', 'age': 31, 'city': None}
```

Built-in functions and methods such as `str.strip`, `str.upper`, `int`, `len` are accepted. **New in 1.3.7** (in 1.3.6 `str.strip` raised `TypeError`).

```python
>>> listorm.asmap({'a': ' x ', 'b': '7'}, a=str.strip, b=int)
{'a': 'x', 'b': 7}
```

Apply one function to every value:

```python
>>> messy = {'title': '  Lamp ', 'maker': ' Acme'}
>>> listorm.asmap(messy, keymap=dict.fromkeys(messy, str.strip))
{'title': 'Lamp', 'maker': 'Acme'}
```

Notes:

- Use `asmap` when the cleaner should receive the value whatever its parameter is called. Use [`asupdate`](#asupdate) when the new value depends on other columns by name.
- Keys the row does not have are ignored.
- A non-callable map value is stored as a constant; a falsy one (`0`, `''`, `None`) is ignored. A `dict` is stored as the value (it is not a lookup table here).
- A callback with more than two parameters raises `ValueError`.

## `asdiff`

```text
asdiff(item1, item2) -> list
```

Returns the keys that both dicts have and whose values differ, in the key order of `item1`. Keys that only one of them has are not reported.

```python
>>> listorm.asdiff({'a': 1, 'b': 2, 'c': 3}, {'a': 1, 'b': 5, 'd': 9})
['b']
```

## `asnumformat`

```text
asnumformat(item, examples) -> dict
```

Converts values to the **type of an example value**, key by key. `examples` is a dict `key: example`. Both arguments are positional (the first parameter is literally named `dict`).

| Example | The value becomes |
|---|---|
| `0` | `int` |
| `0.0` | `float` |
| `''` | `str` |
| key not in `examples` | unchanged |

```python
>>> raw = {'price': '1200', 'rate': '0.5', 'qty': 3, 'memo': 'n/a', 'code': 'A1'}
>>> listorm.asnumformat(raw, {'price': 0, 'rate': 0.0, 'qty': '', 'memo': 0})
{'price': 1200, 'rate': 0.5, 'qty': '3', 'memo': 0, 'code': 'A1'}
```

Notes:

- When a value cannot be converted, **the example itself is used** (`'n/a'` with example `0` becomes `0`). Choose the example as the default you want.
- A float string converts to `int` by truncation: `'12.7'` with example `0` gives `12`.
- With a numeric example, `None` and `''` cannot be converted, so they become the example.
- With a string example (`''`), everything is passed through `str()`, so `None` becomes the text `'None'`. Do not use a string example on a column that may hold `None`.
- Thousands separators are not parsed: `'1,500'` with example `0` gives `0`.

```python
>>> listorm.asnumformat({'a': '12.7', 'b': None, 'c': '1,500'}, {'a': 0, 'b': 0, 'c': 0})
{'a': 12, 'b': 0, 'c': 0}
>>> listorm.asnumformat({'a': None, 'b': 5}, {'a': '', 'b': ''})
{'a': 'None', 'b': '5'}
```
