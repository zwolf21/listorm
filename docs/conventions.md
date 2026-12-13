# Calling conventions

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

[Home](index.md) | **Conventions** | [Row functions](row.md) | [Records functions](records.md) | [Listorm class](listorm-class.md) | [File I/O](io.md) | [Recipes and gotchas](recipes.md)

Every listorm function follows the same few rules. Read this page once; the other pages rely on it.

- [Terms](#terms)
- [Nothing is changed in place](#nothing-is-changed-in-place)
- [Packed and unpacked arguments](#packed-and-unpacked-arguments)
- [Callbacks receive columns by parameter name](#callbacks-receive-columns-by-parameter-name)
- [Constants, dicts and falsy values in a map](#constants-dicts-and-falsy-values-in-a-map)
- [Missing keys](#missing-keys)
- [Helper decorators and internals](#helper-decorators-and-internals)

## Terms

| Term | Meaning |
|---|---|
| row, item | one `dict` |
| records | a `list` of rows (any iterable of dicts works for most functions) |
| column, key | a dict key |
| map | a `dict` of `column: value-or-callback`, such as `updatemap` or `keymap` |

The examples on this page use:

```python
>>> import listorm
>>> row = {'name': 'Ann', 'dept': 'dev', 'age': 31}
>>> users = [
...     {'name': 'Ann', 'dept': 'dev', 'age': 31},
...     {'name': 'Bob', 'dept': 'ops', 'age': 45},
...     {'name': 'Cid', 'dept': 'dev', 'age': 27},
... ]
```

## Nothing is changed in place

Functions return a new list or a new dict. The input is left as it was, so always take the return value.

```python
>>> listorm.addkeys(row, team='core')
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'team': 'core'}
>>> row
{'name': 'Ann', 'dept': 'dev', 'age': 31}
```

Key order is kept. New keys go to the end.

"New list" does not always mean "new row objects". Some functions build new dicts, others return the rows they were given:

| Returns new dicts | Returns the same dict objects |
|---|---|
| `select` (even with only `where=`), `add_column`, `rename`, `drop`, `fillmissed`, `explode`, `join`, `set_enumerate`, `update` (rows that matched) | `where`, `distinct`, `orderby`, `asgroup`, `update` (rows that did not match), `Listorm.filter` |

```python
>>> listorm.select(users, where=lambda age: age > 40)[0] is users[1]
False
>>> listorm.where(users, lambda age: age > 40)[0] is users[1]
True
```

Copies are shallow. A list or dict stored as a value is shared between the old row and the new row.

## Packed and unpacked arguments

Column lists can be given as separate arguments or as one list. Both calls below are the same.

```python
>>> listorm.select(users, 'name', 'age') == listorm.select(users, ['name', 'age'])
True
```

Maps can be given as keyword arguments or as one dict passed by its parameter name.

```python
>>> listorm.update(users, name=str.upper) == listorm.update(users, updatemap={'name': str.upper})
True
```

The dict form must be passed **by keyword**. Passing it as a positional argument raises `TypeError`.

```python
>>> listorm.update(users, {'name': str.upper})
Traceback (most recent call last):
    ...
TypeError: update() got multiple values for argument 'updatemap'
```

Parameter names for the packed form:

| Functions | Column list parameter | Map parameter |
|---|---|---|
| `asvalues`, `asselect`, `values`, `select`, `drop`, `distinct`, `values_count`, `is_unique`, `set_index`, `asdict` | `keys` | |
| `orderby` | `sortkeys` | |
| `set_enumerate` | `groups` | |
| `addkeys`, `add_column`, `asmap` | | `keymap` |
| `asupdate`, `update` | | `updatemap` |
| `asdefault` | | `defaultmap` |
| `asrename`, `rename` | | `renamemap` |
| `set_number_format` | | `formats` |
| `groupby` | `keys` | `aggset` |
| `Listorm` methods | `columns` (`sortkeys` for `orderby`) | same names as the functions |

Use the dict form when:

- a column name is not a valid Python identifier (`'unit price'`, `'a/b'`), or
- a column name is the same as a parameter of the function (`item`, `records`, `where`, `keymap`, `renames`, `excludes`, ...).

```python
>>> listorm.addkeys(row, keymap={'full name': 'Ann Lee'})
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'full name': 'Ann Lee'}
>>> listorm.addkeys({'a': 1}, item=5)
Traceback (most recent call last):
    ...
TypeError: addkeys() got multiple values for argument 'item'
>>> listorm.addkeys({'a': 1}, keymap={'item': 5})
{'a': 1, 'item': 5}
```

Everything after the column list is keyword-only in practice. A positional value placed after the columns is read as one more column name:

```python
>>> listorm.asdict(users, 'name', ['age'])      # wrong: ['age'] becomes part of the key
{('Ann', 31): ('Ann', 'dev', 31), ('Bob', 45): ('Bob', 'ops', 45), ('Cid', 27): ('Cid', 'dev', 27)}
>>> listorm.asdict(users, 'name', select=['age'])
{'Ann': 31, 'Bob': 45, 'Cid': 27}
```

## Callbacks receive columns by parameter name

A callback does not receive the row. It receives the **columns named by its parameters**.

```python
>>> listorm.addkeys(row, label=lambda name, dept: f'{name}@{dept}')
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'label': 'Ann@dev'}
>>> listorm.select(users, 'name', where=lambda dept, age: dept == 'dev' and age > 30)
[{'name': 'Ann'}]
```

To receive the whole row, use `**row`. This is also the way to read a column whose name is not an identifier.

```python
>>> listorm.select(users, 'name', where=lambda **row: row['age'] > 40)
[{'name': 'Bob'}]
```

There are four kinds of callback. They do not follow the same rules.

| Kind | Used by | Receives |
|---|---|---|
| value callback | `addkeys`, `add_column`, `asupdate`, `update`, `asdefault`, function keys of `orderby` | columns by parameter name; falls back to the current value of the target column |
| `where` callback | `select(where=)`, `where`, `update(where=)`, `Listorm.filter`, `Listorm.select(where=)`, `Listorm.update(where=)` | columns by parameter name |
| `asmap` callback | `asmap` only | `(value)` or `(value, row)` by position |
| aggregate callback | `groupby`, `aggregate` | one list: the values of that column in the group |

### Value callbacks

listorm tries these calls in order and uses the first that works:

1. `callback(**row)`: every column as a keyword argument. Works for `lambda **row:` and for functions whose parameters cover all columns.
2. `callback(**matching)`: only the columns whose names match a parameter. This is the normal case.
3. `callback(row[target])`: if **no** parameter name matches a column, the callback gets the current value of the target column as its only argument. This is why `str.upper`, `float`, or a cleaner with any parameter name works in `asupdate` and `update`.

```python
>>> listorm.asupdate(row, name=str.upper, age=lambda v: v + 1)
{'name': 'ANN', 'dept': 'dev', 'age': 32}
```

Consequences:

- **In `addkeys` and `add_column` the target column usually does not exist yet**, so step 3 raises `KeyError`. Name the parameters after existing columns.

  ```python
  >>> listorm.addkeys(row, shout=str.upper)
  Traceback (most recent call last):
      ...
  KeyError: 'shout'
  >>> listorm.addkeys(row, shout=lambda name: name.upper())
  {'name': 'Ann', 'dept': 'dev', 'age': 31, 'shout': 'ANN'}
  ```

- **A parameter that happens to be named like another column receives that column**, not the target value. Give general-purpose cleaners a neutral parameter name such as `value`.

  ```python
  >>> def clean(name):                 # 'name' is also a column
  ...     return str(name).strip()
  >>> listorm.asupdate(row, dept=clean)    # dept gets the value of 'name'
  {'name': 'Ann', 'dept': 'Ann', 'age': 31}
  ```

- **A default value is used only when at least one other parameter matches a column.** If nothing matches, step 3 applies and the default is never used.

  ```python
  >>> rows = [{'price': 2, 'qty': 3}, {'price': 5}]
  >>> listorm.add_column(rows, total=lambda price, qty=1: price * qty)
  [{'price': 2, 'qty': 3, 'total': 6}, {'price': 5, 'total': 5}]
  >>> listorm.add_column(rows, qty=lambda qty=1: qty)
  Traceback (most recent call last):
      ...
  KeyError: 'qty'
  ```

  To fill a column that some rows lack, use [`asdefault`](row.md#asdefault) or [`fillmissed`](records.md#fillmissed) first.

- A required parameter that matches no column, next to one that does, raises `TypeError` (missing argument).
- All callbacks in one call see the row as it was **before** the call. One callback cannot read a column created by another callback in the same call.

  ```python
  >>> listorm.addkeys(row, age=lambda age: age + 1, next_age=lambda age: age + 1)
  {'name': 'Ann', 'dept': 'dev', 'age': 32, 'next_age': 32}
  ```

- Because step 1 and step 2 are separated by catching `TypeError`, a `TypeError` raised *inside* your callback can come back as a different, confusing error (for example a `KeyError` for the target column). If an error makes no sense, call the callback yourself with one row.

### `where` callbacks

`where` must be a callable (anything else raises `ValueError: where must be callable`). listorm calls `where(**row)`, and if that raises `TypeError`, calls it again with only the matching columns. There is no step 3.

- A parameter with **no matching column and no default** raises `TypeError`. This happens when rows have different keys.
- A **default is honoured** here, so give one when a column may be missing.

```python
>>> mixed = [{'kind': 'sale', 'amount': 5}, {'kind': 'refund', 'amount': 2}, {'note': 'x'}]
>>> listorm.select(mixed, where=lambda kind: kind == 'sale')
Traceback (most recent call last):
    ...
TypeError: <lambda>() missing 1 required positional argument: 'kind'
>>> listorm.select(mixed, where=lambda kind=None: kind == 'sale')
[{'kind': 'sale', 'amount': 5}]
```

`where` is evaluated on the original row, so it can use columns that `select` does not return.

### `asmap` callbacks

[`asmap`](row.md#asmap) is positional. A callback with one parameter gets the value. A callback with two parameters gets `(value, row)`. Parameter names do not matter. More than two parameters raises `ValueError`.

```python
>>> listorm.asmap(row, name=lambda v: v.upper(), dept=lambda v, r: f"{v}/{r['age']}")
{'name': 'ANN', 'dept': 'dev/31', 'age': 31}
```

### Aggregate callbacks

In [`groupby`](records.md#groupby) the callback for a column receives the list of that column's values in the group. `sum`, `len`, `max`, `min`, `list`, `set` work as they are.

```python
>>> listorm.groupby(users, 'dept', age=sum, name=list)
[{'dept': 'dev', 'age': 58, 'name': ['Ann', 'Cid']}, {'dept': 'ops', 'age': 45, 'name': ['Bob']}]
```

## Constants, dicts and falsy values in a map

A map value does not have to be a callback.

| Map value | `addkeys`, `add_column`, `asdefault` | `asupdate`, `update` | `asmap` |
|---|---|---|---|
| callable | value callback | value callback | `asmap` callback |
| constant (`'x'`, `5`, `[1]`) | stored | stored | stored |
| falsy constant (`0`, `''`, `None`, `[]`, `False`) | stored | **ignored**, the column keeps its value | **ignored** |
| `dict` | **lookup table** for the current value of that column | lookup table | stored as the value |

A dict is read as a translation table: the current value of the column is looked up in it, and kept when it is not found.

```python
>>> listorm.asupdate(row, dept={'dev': 'Development', 'ops': 'Operations'})
{'name': 'Ann', 'dept': 'Development', 'age': 31}
>>> listorm.asupdate(row, dept={'hr': 'People'})
{'name': 'Ann', 'dept': 'dev', 'age': 31}
```

This means **you cannot store a dict as a new value through a map**. The column does not exist yet, so the lookup raises `KeyError`. Put dict values in the first argument instead.

```python
>>> listorm.addkeys(row, meta={'source': 'hr'})
Traceback (most recent call last):
    ...
KeyError: 'meta'
>>> listorm.addkeys({'meta': {'source': 'hr'}}, **row)
{'meta': {'source': 'hr'}, 'name': 'Ann', 'dept': 'dev', 'age': 31}
```

`asupdate` and `update` skip falsy values, so they cannot set a column to `0`, `''`, `None` or `[]`. Use `addkeys` / `add_column` (they overwrite existing keys), or a callback that returns the value.

```python
>>> listorm.asupdate(row, age=0)
{'name': 'Ann', 'dept': 'dev', 'age': 31}
>>> listorm.addkeys(row, age=0)
{'name': 'Ann', 'dept': 'dev', 'age': 0}
>>> listorm.asupdate(row, age=lambda v: 0)
{'name': 'Ann', 'dept': 'dev', 'age': 0}
```

## Missing keys

Most functions do not raise when a row lacks a key. Know which ones stay silent.

| Function | A named key is not in the row |
|---|---|
| `asvalues`, `values` | skipped; the tuple is shorter, or `()` when nothing is left. `asvalues(..., exact=True)` raises `KeyError` |
| `asselect`, `select`, `Listorm.select` | skipped; `strict=True` raises `KeyError` (New in 1.3.7) |
| `drop`, `excludes=` | ignored |
| `asupdate`, `update`, `asmap` | ignored; these never create a key |
| `asrename`, `rename` | ignored |
| `addkeys`, `add_column` | the key is created (an existing key is overwritten) |
| `asdefault`, `fillmissed` | the key is created only where it is missing |
| `orderby` | `KeyError` |
| `asgroup`, `groupby`, `distinct`, `values_count`, `join`, `set_enumerate` (key columns) | the row is grouped under the key `()` |
| `where` callbacks | `TypeError`, unless the parameter has a default |

```python
>>> listorm.values(mixed, 'kind')
['sale', 'refund', ()]
>>> listorm.select(mixed, 'kind', strict=True)
Traceback (most recent call last):
    ...
KeyError: "no such keys: ['kind']"
```

## Helper decorators and internals

These names are importable from `listorm` because the package has no `__all__`. The three decorators are safe to use in your own code. The `reduce_*` call helpers and `number_format` are internals; they are listed so that you know what they are when you meet them.

### `pluralize_params`

```text
pluralize_params(*names)
```

Decorator. If the named argument is a single value, it is wrapped in a 1-tuple. Lists and tuples are passed through. `None` stays `None`.

```python
>>> @listorm.pluralize_params('ids')
... def load(ids, verbose=False):
...     return ids
>>> load(7), load('a'), load([1, 2]), load(None)
((7,), ('a',), [1, 2], None)
```

### `reduce_args`

```text
reduce_args(name)
```

Decorator behind the unpacked column lists. Every positional argument from the named parameter onward is collected into one flat list.

```python
>>> @listorm.reduce_args('keys')
... def pick(row, keys, *, flag=False):
...     return keys
>>> pick({}, 'a', 'b'), pick({}, ['a', 'b']), pick({}, ['a'], 'b'), pick({})
(['a', 'b'], ['a', 'b'], ['a', 'b'], [])
```

### `reduce_kwargs`

```text
reduce_kwargs(name)
```

Decorator behind the unpacked maps. Keyword arguments that are not parameters of the function are collected into one dict and passed as the named parameter.

```python
>>> @listorm.reduce_kwargs('changes')
... def apply(row, *, changes, flag=False):
...     return changes, flag
>>> apply({}, a=1, b=2, flag=True)
({'a': 1, 'b': 2}, True)
>>> apply({}, changes={'a': 1})
({'a': 1}, False)
```

### `reduce_where`

```text
reduce_where(item, where)
```

Calls a `where` callback on one row with the rules above. Returns `True` when `where` is `None`.

```python
>>> listorm.reduce_where({'a': 1, 'b': 2}, lambda a: a == 1)
True
```

### `reduce_callback`

```text
reduce_callback(item, key=None, app=None)
```

Applies one map value (callback, constant or lookup dict) to one row with the value-callback rules above. Returns `{key: value}`, or the bare value when `key` is `None`.

```python
>>> listorm.reduce_callback({'a': 1, 'b': 2}, 'c', lambda a, b: a + b)
{'c': 3}
>>> listorm.reduce_callback({'a': 1, 'b': 2}, app=lambda a, b: a + b)
3
```

### `reduce_args_count`

```text
reduce_args_count(app, *args)
```

Calls `app` with as many of `args` as it has parameters (at most two). Used by `asmap`. A non-callable `app` is returned as it is.

```python
>>> listorm.reduce_args_count(lambda v: v * 2, 3, {'x': 1})
6
>>> listorm.reduce_args_count(lambda v, r: r, 3, {'x': 1})
{'x': 1}
```

### `number_format`

```text
number_format(value, example)
```

Converts `value` to the type of `example`. Used by [`asnumformat`](row.md#asnumformat) and [`set_number_format`](records.md#set_number_format). If the conversion fails, it tries through `float` first, and returns `example` itself when that fails too. `example=None` returns the value unchanged.

```python
>>> listorm.number_format('12.5', 0), listorm.number_format('x', 0.0), listorm.number_format(3, ''), listorm.number_format('7', None)
(12, 0.0, '3', '7')
```
