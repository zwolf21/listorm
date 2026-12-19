# Records functions (a list of dicts)

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

[Home](index.md) | [Conventions](conventions.md) | [Row functions](row.md) | **Records functions** | [Listorm class](listorm-class.md) | [File I/O](io.md) | [Recipes and gotchas](recipes.md)

Functions that take a list of dicts ("records") and return a new list. The input list and its rows are never changed.

| Group | Functions |
|---|---|
| [Selecting and filtering](#selecting-and-filtering) | [`select`](#select), [`where`](#where), [`values`](#values), [`drop`](#drop), [`distinct`](#distinct) |
| [Changing rows](#changing-rows) | [`update`](#update), [`add_column`](#add_column), [`rename`](#rename), [`explode`](#explode), [`set_enumerate`](#set_enumerate), [`fillmissed`](#fillmissed), [`set_number_format`](#set_number_format) |
| [Inspecting](#inspecting) | [`get_allkeys`](#get_allkeys), [`values_count`](#values_count), [`is_unique`](#is_unique), [`guess_type`](#guess_type) |
| [Sorting and grouping](#sorting-and-grouping) | [`orderby`](#orderby), [`groupby`](#groupby), [`asgroup`](#asgroup), [`aggregate`](#aggregate), [`asdict`](#asdict), [`set_index`](#set_index) |
| [Combining two lists](#combining-two-lists) | [`join`](#join), [`product`](#product), [`diff`](#diff), [`merge`](#merge) |

Signatures are written in the unpacked style. Column lists can also be passed as one list, and maps as one dict by keyword; see [Packed and unpacked arguments](conventions.md#packed-and-unpacked-arguments). Callbacks follow [Callbacks receive columns by parameter name](conventions.md#callbacks-receive-columns-by-parameter-name).

The examples use:

```python
>>> import listorm
>>> users = [
...     {'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'},
...     {'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'},
...     {'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo'},
...     {'name': 'Dee', 'dept': 'ops', 'age': 38, 'city': 'Kyiv'},
...     {'name': 'Eve', 'dept': 'dev', 'age': 45, 'city': 'Lima'},
... ]
>>> orders = [
...     {'name': 'Ann', 'item': 'desk', 'qty': 1},
...     {'name': 'Cid', 'item': 'lamp', 'qty': 2},
...     {'name': 'Ann', 'item': 'chair', 'qty': 4},
...     {'name': 'Zed', 'item': 'lamp', 'qty': 1},
... ]
>>> mixed = [{'kind': 'sale', 'amount': 5}, {'kind': 'refund', 'amount': 2}, {'note': 'x'}]
```

## Selecting and filtering

### `select`

```text
select(records, *keys, excludes=None, where=None, strict=False) -> list[dict]
```

Picks columns and filters rows in one call. Returns new dicts.

| Parameter | Meaning |
|---|---|
| `keys` | columns to keep, in this order. No keys means all columns |
| `excludes` | columns to leave out |
| `where` | [`where` callback](conventions.md#where-callbacks); only rows for which it returns true are kept |
| `strict` | `True`: raise `KeyError` if any returned row lacks one of `keys`. Default `False` leaves the key out. **New in 1.3.7** |

```python
>>> listorm.select(users, 'name', 'age', where=lambda age: age > 40)
[{'name': 'Bob', 'age': 45}, {'name': 'Eve', 'age': 45}]
>>> listorm.select(users, ['name', 'dept'], where=lambda dept, city: dept == 'dev' and city == 'Oslo')
[{'name': 'Ann', 'dept': 'dev'}, {'name': 'Cid', 'dept': 'dev'}]
>>> listorm.select(users[:2], excludes=['age', 'city'])
[{'name': 'Ann', 'dept': 'dev'}, {'name': 'Bob', 'dept': 'ops'}]
```

Notes:

- `where` is evaluated on the original row. It may use columns that are not in `keys`.
- A column that a row does not have is left out of that row; it is not filled with `None`.

  ```python
  >>> listorm.select(mixed, 'kind', 'note')
  [{'kind': 'sale'}, {'kind': 'refund'}, {'note': 'x'}]
  >>> listorm.select(mixed, 'kind', strict=True)
  Traceback (most recent call last):
      ...
  KeyError: "no such keys: ['kind']"
  ```

- When rows have different keys, give the `where` parameter a default, or it raises `TypeError` on the rows that lack the column:

  ```python
  >>> listorm.select(mixed, where=lambda kind=None: kind == 'sale')
  [{'kind': 'sale', 'amount': 5}]
  ```

- `select` always builds new dicts, even with only `where=`. Use [`where`](#where) when you need the original row objects, or want to skip the copying.
- Any iterable of dicts is accepted. The result is a list.

### `where`

```text
where(records, where) -> list[dict]
```

**New in 1.3.7.** Filters rows and returns **the same dict objects** (no copies). The callback follows the same rules as `select(where=)`.

```python
>>> seniors = listorm.where(users, lambda age: age > 40)
>>> seniors
[{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'}, {'name': 'Eve', 'dept': 'dev', 'age': 45, 'city': 'Lima'}]
>>> seniors[0] is users[1]
True
```

On versions before 1.3.7 use `select(records, where=...)`, which returns copies.

### `values`

```text
values(records, *keys, flat_one=True) -> list
```

Extracts column values. One key gives a flat list of values. Several keys give a list of tuples. No keys gives a tuple of all values per row.

```python
>>> listorm.values(users, 'name')
['Ann', 'Bob', 'Cid', 'Dee', 'Eve']
>>> listorm.values(users, 'name', 'age')
[('Ann', 31), ('Bob', 45), ('Cid', 27), ('Dee', 38), ('Eve', 45)]
>>> listorm.values(users[:2], ['name', 'age'])
[('Ann', 31), ('Bob', 45)]
>>> listorm.values(users[:2], 'name', flat_one=False)
[('Ann',), ('Bob',)]
>>> listorm.values(users[:2])
[('Ann', 'dev', 31, 'Oslo'), ('Bob', 'ops', 45, 'Lima')]
```

Typical uses: `set(values(saved, 'id'))` for "already seen" checks, `sum(values(rows, 'qty'))`, `sorted(set(values(rows, 'dept')))`.

Notes:

- A row that lacks the key contributes `()`, not `None`, and no error is raised. With several keys the tuple is shorter.

  ```python
  >>> listorm.values(mixed, 'kind')
  ['sale', 'refund', ()]
  >>> listorm.values(mixed, 'kind', 'amount')
  [('sale', 5), ('refund', 2), ()]
  ```

- `flat_one=False` gives 1-tuples for a single key. Use it when the number of keys is decided at run time.

### `drop`

```text
drop(records, *keys) -> list[dict]
```

Removes columns. Same as `select(records, excludes=keys)`. Names that are not present are ignored.

```python
>>> listorm.drop(users[:2], 'age', 'city')
[{'name': 'Ann', 'dept': 'dev'}, {'name': 'Bob', 'dept': 'ops'}]
```

### `distinct`

```text
distinct(records, *keys, keep_first=True, singles=False) -> list
```

Removes rows with a duplicate value (or combination of values) in `keys`. The order of first appearance is kept, and the original row objects are returned.

| Parameter | Meaning |
|---|---|
| `keys` | columns that define a duplicate. No keys means the whole row (every value must be hashable) |
| `keep_first` | `True` (default) keeps the first row of each duplicate set, `False` keeps the last |
| `singles` | `True` drops every row that had a duplicate, leaving only rows that were unique from the start |

```python
>>> listorm.values(listorm.distinct(users, 'dept'), 'name')
['Ann', 'Bob']
>>> listorm.values(listorm.distinct(users, 'dept', keep_first=False), 'name')
['Dee', 'Eve']
>>> listorm.values(listorm.distinct(users, 'dept', 'city'), 'name')
['Ann', 'Bob', 'Dee', 'Eve']
>>> listorm.distinct(users, 'city', singles=True)
[{'name': 'Dee', 'dept': 'ops', 'age': 38, 'city': 'Kyiv'}]
```

It also works on a list of plain hashable values:

```python
>>> listorm.distinct([3, 1, 3, 2, 1])
[3, 1, 2]
>>> listorm.distinct([3, 1, 3, 2, 1], singles=True)
[2]
```

The key values must be hashable. A key column that holds lists raises `TypeError`.

## Changing rows

### `update`

```text
update(records, where=None, **updatemap) -> list[dict]
update(records, updatemap={...}, where=None) -> list[dict]
```

Changes values of **existing** columns, in the rows selected by `where` (all rows when `where` is omitted). It applies [`asupdate`](row.md#asupdate) to each selected row, so the same rules hold.

```python
>>> for r in listorm.update(users, age=lambda age: age + 1, where=lambda dept: dept == 'dev'): print(r)
{'name': 'Ann', 'dept': 'dev', 'age': 32, 'city': 'Oslo'}
{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'}
{'name': 'Cid', 'dept': 'dev', 'age': 28, 'city': 'Oslo'}
{'name': 'Dee', 'dept': 'ops', 'age': 38, 'city': 'Kyiv'}
{'name': 'Eve', 'dept': 'dev', 'age': 46, 'city': 'Lima'}
>>> listorm.update(users[:2], name=str.upper, dept={'dev': 'Development', 'ops': 'Operations'})
[{'name': 'ANN', 'dept': 'Development', 'age': 31, 'city': 'Oslo'}, {'name': 'BOB', 'dept': 'Operations', 'age': 45, 'city': 'Lima'}]
```

Notes:

- `update` **cannot create a column**. An unknown name is ignored. Use [`add_column`](#add_column).

  ```python
  >>> listorm.update(users[:1], team='core')
  [{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'}]
  ```

- A falsy constant (`0`, `''`, `None`, `[]`) is ignored. Use `add_column`, or a callback that returns the value.
- `where` applies to whole rows. For different conditions per column, call `update` more than once.
- Rows that do not match `where` are returned as the same objects; matched rows are new dicts.
- A column named `where` or `records` cannot be given as a keyword. Use `updatemap={...}`.

### `add_column`

```text
add_column(records, **keymap) -> list[dict]
add_column(records, keymap={...}) -> list[dict]
```

Adds columns to every row, from constants or [value callbacks](conventions.md#value-callbacks). An existing column is overwritten. It applies [`addkeys`](row.md#addkeys) to each row.

```python
>>> for r in listorm.add_column(users, senior=lambda age: age >= 40, source='hr'): print(r)
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'senior': False, 'source': 'hr'}
{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima', 'senior': True, 'source': 'hr'}
{'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo', 'senior': False, 'source': 'hr'}
{'name': 'Dee', 'dept': 'ops', 'age': 38, 'city': 'Kyiv', 'senior': False, 'source': 'hr'}
{'name': 'Eve', 'dept': 'dev', 'age': 45, 'city': 'Lima', 'senior': True, 'source': 'hr'}
>>> listorm.add_column(users[:1], keymap={'name/dept': lambda name, dept: f'{name}/{dept}'})
[{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'name/dept': 'Ann/dev'}]
```

Notes:

- Callback parameters must be names of existing columns. A callback that matches no column raises `KeyError` for the new column name.
- A callback parameter for a column that some rows lack raises `TypeError` (or `KeyError`, when it is the only parameter) on those rows. A default value helps only when another parameter matches. Normalize first with [`fillmissed`](#fillmissed) or [`asdefault`](row.md#asdefault).
- A `dict` value is a lookup table, not a value; see [Constants, dicts and falsy values in a map](conventions.md#constants-dicts-and-falsy-values-in-a-map).
- There is no `where`. To add a value to some rows only, compute it in the callback (`flag=lambda age: 'x' if age > 40 else None`).

### `rename`

```text
rename(records, **renamemap) -> list[dict]
rename(records, renamemap={...}) -> list[dict]
```

Renames columns, `old=new`. Column order is kept.

```python
>>> listorm.rename(users[:2], name='who', city='town')
[{'who': 'Ann', 'dept': 'dev', 'age': 31, 'town': 'Oslo'}, {'who': 'Bob', 'dept': 'ops', 'age': 45, 'town': 'Lima'}]
>>> listorm.rename(users[:1], renamemap={'name': 'full name'})
[{'full name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'}]
```

### `explode`

```text
explode(records, key, *, index=None, start=1, unpack=False, keep_empty=False) -> list[dict]
```

**New in 1.3.7.** Spreads a list column into rows: one row per element, the other columns copied.

| Parameter | Meaning |
|---|---|
| `key` | the column that holds a `list` or `tuple`. Any other value (a string, a number, a dict) counts as one element |
| `index` | if given, the name of a new column that receives the position of the element in its list |
| `start` | first position number, default `1` |
| `unpack` | `True`: when an element is a dict, its keys are put into the row and the `key` column is removed. Elements that are not dicts stay under `key` |
| `keep_empty` | `False` (default): rows whose list is empty, `None` or missing are dropped. `True`: they stay as one row with `key` set to `None` (and `index` set to `None`) |

```python
>>> posts = [{'id': 1, 'tags': ['a', 'b']}, {'id': 2, 'tags': []}, {'id': 3, 'tags': 'solo'}, {'id': 4}]
>>> for r in listorm.explode(posts, 'tags', index='n'): print(r)
{'id': 1, 'tags': 'a', 'n': 1}
{'id': 1, 'tags': 'b', 'n': 2}
{'id': 3, 'tags': 'solo', 'n': 1}
>>> for r in listorm.explode(posts, 'tags', index='n', keep_empty=True): print(r)
{'id': 1, 'tags': 'a', 'n': 1}
{'id': 1, 'tags': 'b', 'n': 2}
{'id': 2, 'tags': None, 'n': None}
{'id': 3, 'tags': 'solo', 'n': 1}
{'id': 4, 'tags': None, 'n': None}
```

A list of dicts becomes flat rows with `unpack=True`:

```python
>>> albums = [
...     {'album': 'A', 'tracks': [{'title': 't1', 'sec': 200}, {'title': 't2', 'sec': 180}]},
...     {'album': 'B', 'tracks': [{'title': 't3', 'sec': 240}]},
... ]
>>> for r in listorm.explode(albums, 'tracks', index='no', unpack=True): print(r)
{'album': 'A', 'title': 't1', 'sec': 200, 'no': 1}
{'album': 'A', 'title': 't2', 'sec': 180, 'no': 2}
{'album': 'B', 'title': 't3', 'sec': 240, 'no': 1}
>>> listorm.explode(albums[1:], 'tracks')
[{'album': 'B', 'tracks': {'title': 't3', 'sec': 240}}]
```

Notes:

- With `unpack=True`, a key of the element overwrites a row column of the same name. Select or rename first if they clash.
- Only `list` and `tuple` are spread. A `set` or a generator is treated as one element.
- Select the columns you need before exploding (`explode(select(rows, 'id', 'tags'), 'tags')`), so the copies stay small.

### `set_enumerate`

```text
set_enumerate(records, *groups, enum_column_name='_idx') -> list[dict]
```

Adds a running number column. Numbering **starts at 0**. With `groups`, numbering restarts for each combination of values in those columns.

```python
>>> staff = listorm.select(users, 'name', 'dept')
>>> for r in listorm.set_enumerate(staff): print(r)
{'name': 'Ann', 'dept': 'dev', '_idx': 0}
{'name': 'Bob', 'dept': 'ops', '_idx': 1}
{'name': 'Cid', 'dept': 'dev', '_idx': 2}
{'name': 'Dee', 'dept': 'ops', '_idx': 3}
{'name': 'Eve', 'dept': 'dev', '_idx': 4}
>>> for r in listorm.set_enumerate(staff, 'dept', enum_column_name='seq'): print(r)
{'name': 'Ann', 'dept': 'dev', 'seq': 0}
{'name': 'Bob', 'dept': 'ops', 'seq': 0}
{'name': 'Cid', 'dept': 'dev', 'seq': 1}
{'name': 'Dee', 'dept': 'ops', 'seq': 1}
{'name': 'Eve', 'dept': 'dev', 'seq': 2}
```

Notes:

- `enum_column_name` must be passed by keyword. A second positional argument is read as another group column.
- For numbering from 1, follow with `add_column(rows, seq=lambda seq: seq + 1)`.
- Use the group form to tell apart rows that are otherwise identical (first, second, third occurrence of the same content).

### `fillmissed`

```text
fillmissed(records, value=None) -> list[dict]
```

Makes every row have every key that appears anywhere in the list. Missing keys are added with `value`.

```python
>>> for r in listorm.fillmissed(mixed): print(r)
{'kind': 'sale', 'amount': 5, 'note': None}
{'kind': 'refund', 'amount': 2, 'note': None}
{'note': 'x', 'kind': None, 'amount': None}
>>> listorm.fillmissed(mixed, '')[2]
{'note': 'x', 'kind': '', 'amount': ''}
```

Added keys go to the end of each row, so key order can differ between rows. To get one order, select by [`get_allkeys`](#get_allkeys):

```python
>>> for r in listorm.select(listorm.fillmissed(mixed), listorm.get_allkeys(mixed)): print(r)
{'kind': 'sale', 'amount': 5, 'note': None}
{'kind': 'refund', 'amount': 2, 'note': None}
{'kind': None, 'amount': None, 'note': 'x'}
```

To fill with a different default per column, map [`asdefault`](row.md#asdefault) over the rows instead.

### `set_number_format`

```text
set_number_format(records, **formats) -> list[dict]
set_number_format(records, formats={...}) -> list[dict]
```

Converts column values to the type of an example value: `0` for `int`, `0.0` for `float`, `''` for `str`. It applies [`asnumformat`](row.md#asnumformat) to each row. A value that cannot be converted is replaced by the example itself.

```python
>>> raw = [{'price': '1200', 'rate': '0.5', 'qty': 3, 'memo': 'n/a'}]
>>> listorm.set_number_format(raw, price=0, rate=0.0, qty='', memo=0)
[{'price': 1200, 'rate': 0.5, 'qty': '3', 'memo': 0}]
>>> listorm.set_number_format([{'unit price': '12'}], formats={'unit price': 0.0})
[{'unit price': 12.0}]
```

Useful after [`read_csv`](io.md#read_csv), which returns every value as `str`. With a string example (`''`), `None` becomes the text `'None'`; see the notes of [`asnumformat`](row.md#asnumformat).

## Inspecting

### `get_allkeys`

```text
get_allkeys(records) -> list
```

Returns every key that appears in any row, in order of first appearance.

```python
>>> listorm.get_allkeys(mixed)
['kind', 'amount', 'note']
```

### `values_count`

```text
values_count(records, *keys) -> dict
```

Counts rows per value. With several keys, the dict keys are tuples.

```python
>>> listorm.values_count(users, 'dept')
{'dev': 3, 'ops': 2}
>>> listorm.values_count(users, 'dept', 'city')
{('dev', 'Oslo'): 2, ('ops', 'Lima'): 1, ('ops', 'Kyiv'): 1, ('dev', 'Lima'): 1}
```

Rows that lack the key are counted under `()`.

### `is_unique`

```text
is_unique(records, *keys) -> bool
```

`True` when no two rows share the same value (or combination of values) in `keys`. An empty list is unique.

```python
>>> listorm.is_unique(users, 'name'), listorm.is_unique(users, 'dept'), listorm.is_unique(users, 'dept', 'name')
(True, False, True)
```

### `guess_type`

```text
guess_type(records, key)
```

**Broken in this version; do not use.** It is meant to return the type of the first non-empty value of a column, but every call raises `UnboundLocalError`.

```python
>>> listorm.guess_type(users, 'age')
Traceback (most recent call last):
    ...
UnboundLocalError: cannot access local variable 'values' where it is not associated with a value
```

Write `type(next(filter(None, listorm.values(users, 'age'))))` instead.

## Sorting and grouping

### `orderby`

```text
orderby(records, *sortkeys) -> list[dict]
```

Sorts rows. Each sort key is a column name (`'age'`), a column name with a leading `-` for descending order (`'-age'`), or a callback that returns the sort value. Earlier keys take priority.

```python
>>> for r in listorm.orderby(users, 'dept', '-age'): print(r)
{'name': 'Eve', 'dept': 'dev', 'age': 45, 'city': 'Lima'}
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'}
{'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo'}
{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'}
{'name': 'Dee', 'dept': 'ops', 'age': 38, 'city': 'Kyiv'}
>>> listorm.values(listorm.orderby(users, lambda city: len(city), '-name'), 'name')
['Eve', 'Dee', 'Cid', 'Bob', 'Ann']
>>> listorm.values(listorm.orderby(users, lambda age: -age), 'name')
['Bob', 'Eve', 'Dee', 'Ann', 'Cid']
```

Notes:

- The sort is stable: rows that compare equal keep their original order.
- A callback key cannot take a `-` prefix. Return a negated value for descending order.
- A row that lacks a sort column raises `KeyError`. `None` mixed with other values raises `TypeError` (Python cannot compare them). Filter or fill first.
- The result is a new list holding the same row objects.

### `groupby`

```text
groupby(records, *keys, renames=None, groupset_name=None, **aggset) -> list[dict]
groupby(records, keys, aggset={...}, renames=None, groupset_name=None) -> list[dict]
```

Groups rows by `keys` and reduces each group to one row.

| Parameter | Meaning |
|---|---|
| `keys` | columns to group by (names only) |
| `aggset` | `column=function`. The function receives the list of that column's values in the group and returns one value |
| `renames` | `{column: output_name}` for the aggregated columns |
| `groupset_name` | if given, each result row also gets this column, holding the list of the group's original rows |

The result has the key columns, then one column per `aggset` entry. Other columns are dropped. Groups come in order of first appearance.

```python
>>> listorm.groupby(users, 'dept', age=sum, name=len, renames={'age': 'age_sum', 'name': 'n'})
[{'dept': 'dev', 'age_sum': 103, 'n': 3}, {'dept': 'ops', 'age_sum': 83, 'n': 2}]
>>> for r in listorm.groupby(users, ['dept', 'city'], aggset={'age': lambda ages: sum(ages) / len(ages)}): print(r)
{'dept': 'dev', 'city': 'Oslo', 'age': 29.0}
{'dept': 'ops', 'city': 'Lima', 'age': 45.0}
{'dept': 'ops', 'city': 'Kyiv', 'age': 38.0}
{'dept': 'dev', 'city': 'Lima', 'age': 45.0}
>>> listorm.groupby(listorm.select(users, 'name', 'dept'), 'dept', name=len, groupset_name='rows')[1]
{'dept': 'ops', 'name': 2, 'rows': [{'name': 'Bob', 'dept': 'ops'}, {'name': 'Dee', 'dept': 'ops'}]}
```

Notes:

- To count rows, aggregate any column with `len` and rename it.
- One column takes one aggregate function. For two results from one column, return a tuple or a dict from the function, or copy the column first with `add_column`.

  ```python
  >>> listorm.groupby(users, 'dept', age=lambda ages: (min(ages), max(ages)))
  [{'dept': 'dev', 'age': (27, 45)}, {'dept': 'ops', 'age': (38, 45)}]
  ```

- Aggregating a key column without a rename overwrites the key in the result (`groupby(users, 'dept', dept=len)` gives `[{'dept': 3}, {'dept': 2}]`). Give it a name in `renames`.
- **A function is not accepted as a key.** It raises `TypeError` (**New in 1.3.7**; older versions silently put all rows into one group). Add the computed column first, then group by its name:

  ```python
  >>> listorm.groupby(users, lambda name: name[0], age=sum)
  Traceback (most recent call last):
      ...
  TypeError: keys must be column names, not a function. add the computed column first(add_column) then group by its name
  >>> by_decade = listorm.add_column(users, decade=lambda age: age // 10 * 10)
  >>> listorm.groupby(by_decade, 'decade', name=list)
  [{'decade': 30, 'name': ['Ann', 'Dee']}, {'decade': 40, 'name': ['Bob', 'Eve']}, {'decade': 20, 'name': ['Cid']}]
  ```

- **An empty key list does not mean "one group for everything".** It groups by the whole row, so only identical rows fall together. To aggregate the whole list, use [`aggregate`](#aggregate) on the list (1.3.9):

  ```python
  >>> listorm.aggregate(users, age=sum, name=list)
  [{'age': 186, 'name': ['Ann', 'Bob', 'Cid', 'Dee', 'Eve']}]
  ```

- A row that lacks an aggregated column contributes `()` to the list given to the function. A column named in `aggset` that no row has gives a list of `()`. Filter inside the function if rows are uneven.

  ```python
  >>> listorm.groupby(mixed, 'kind', amount=list)
  [{'kind': 'sale', 'amount': [5]}, {'kind': 'refund', 'amount': [2]}, {'amount': [()]}]
  ```

- Columns named `renames`, `groupset_name`, `keys` or `records` must go through `aggset={...}`.
- An empty input gives `[]`.

### `asgroup`

```text
asgroup(records, keys, with_pos=False) -> dict
```

Groups rows into a dict `key value -> list of rows`. The rows are the original objects. `keys` is one column name or one list of names (this function does not take unpacked names).

```python
>>> groups = listorm.asgroup(listorm.select(users, 'name', 'dept'), 'dept')
>>> groups
{'dev': [{'name': 'Ann', 'dept': 'dev'}, {'name': 'Cid', 'dept': 'dev'}, {'name': 'Eve', 'dept': 'dev'}], 'ops': [{'name': 'Bob', 'dept': 'ops'}, {'name': 'Dee', 'dept': 'ops'}]}
>>> list(listorm.asgroup(users, ['dept', 'city']))
[('dev', 'Oslo'), ('ops', 'Lima'), ('ops', 'Kyiv'), ('dev', 'Lima')]
```

With one key the dict keys are the bare values; with several they are tuples. `with_pos=True` stores `(position, row)` pairs instead of rows.

```python
>>> listorm.asgroup(listorm.select(users[:3], 'name', 'dept'), 'dept', with_pos=True)
{'dev': [(0, {'name': 'Ann', 'dept': 'dev'}), (2, {'name': 'Cid', 'dept': 'dev'})], 'ops': [(1, {'name': 'Bob', 'dept': 'ops'})]}
```

### `aggregate`

```text
aggregate(grouped, keys=None, aggset=None, aliases=None, groupset_name=None, **more_aggset) -> list[dict]
```

The second half of `groupby`: reduces the output of [`asgroup`](#asgroup) to one row per group. `groupby(records, keys, aggset=a, renames=r)` is `aggregate(asgroup(records, keys), keys, a, r)`.

```python
>>> listorm.aggregate(listorm.asgroup(users, 'dept'), ['dept'], {'age': max}, {'age': 'oldest'})
[{'dept': 'dev', 'oldest': 45}, {'dept': 'ops', 'oldest': 45}]
```

**New in 1.3.9:**

- A plain list is taken as one group, so `aggregate` totals a whole list. Aggregate columns can be given as keywords.

  ```python
  >>> listorm.aggregate(users, age=sum, name=len)
  [{'age': 186, 'name': 5}]
  ```

- Only `keys` are copied from the group's first row. With no keys the row holds only the aggregated columns (before 1.3.9, `keys=[]` copied the whole first row).
- An empty group gives each function an empty list: `aggregate([], age=sum, name=len)` → `[{'age': 0, 'name': 0}]` (before 1.3.9, `IndexError`).

### `asdict`

```text
asdict(records, *keys, select=None, type='values') -> dict
```

Builds a lookup dict from records: `key value -> row content`.

| Parameter | Meaning |
|---|---|
| `keys` | columns that form the dict key. One key gives bare values, several give tuples |
| `select` | columns to keep as the content. `None` keeps all. Must be passed by keyword |
| `type` | `'values'` (default): the content is a value (one column) or a tuple of values. `'records'`: the content is a dict |

```python
>>> listorm.asdict(users, 'name', select=['age'])
{'Ann': 31, 'Bob': 45, 'Cid': 27, 'Dee': 38, 'Eve': 45}
>>> listorm.asdict(users[:2], 'name', select=['age', 'city'])
{'Ann': (31, 'Oslo'), 'Bob': (45, 'Lima')}
>>> listorm.asdict(users[:2], 'name', select=['age', 'city'], type='records')
{'Ann': {'age': 31, 'city': 'Oslo'}, 'Bob': {'age': 45, 'city': 'Lima'}}
>>> listorm.asdict(users[:2], 'dept', 'city', select=['name'])
{('dev', 'Oslo'): 'Ann', ('ops', 'Lima'): 'Bob'}
```

When the key is not unique, the **last** row wins without a warning. Check with [`is_unique`](#is_unique) if that matters, or use [`asgroup`](#asgroup) to keep all rows.

```python
>>> listorm.asdict(users, 'dept', select=['name'])
{'dev': 'Eve', 'ops': 'Dee'}
```

### `set_index`

```text
set_index(records, *keys) -> list[tuple]
```

Returns `(key value, row)` pairs, one per row, in the original order. With several keys the key value is a tuple.

```python
>>> listorm.set_index(listorm.select(users[:2], 'name', 'dept'), 'name')
[('Ann', {'name': 'Ann', 'dept': 'dev'}), ('Bob', {'name': 'Bob', 'dept': 'ops'})]
```

## Combining two lists

### `join`

```text
join(left, right, on=None, left_on=None, right_on=None, how='inner') -> list[dict]
```

SQL-style join of two lists of dicts.

| Parameter | Meaning |
|---|---|
| `on` | key column(s) with the same name on both sides: one name or a list of names |
| `left_on`, `right_on` | key column(s) when the names differ. Both are required if `on` is not given |
| `how` | `'inner'` (default), `'left'`, `'right'` or `'outer'` |

```python
>>> for r in listorm.join(users, orders, on='name'): print(r)
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'item': 'desk', 'qty': 1}
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'item': 'chair', 'qty': 4}
{'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo', 'item': 'lamp', 'qty': 2}
>>> for r in listorm.join(users[:3], orders, on='name', how='outer'): print(r)
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'item': 'desk', 'qty': 1}
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'item': 'chair', 'qty': 4}
{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'}
{'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo', 'item': 'lamp', 'qty': 2}
{'name': 'Zed', 'item': 'lamp', 'qty': 1}
```

Different key names:

```python
>>> purchases = listorm.rename(orders, name='buyer')
>>> listorm.join(users[:1], purchases, left_on='name', right_on='buyer')[0]
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'buyer': 'Ann', 'item': 'desk', 'qty': 1}
```

Notes:

- **Unmatched rows are not padded.** In a `left`, `right` or `outer` join, a row without a partner keeps only its own columns (see `Bob` and `Zed` above). Apply [`fillmissed`](#fillmissed) to the result when every row must have every column. [`Listorm.join`](listorm-class.md#join) pads by default.
- When both sides have a non-key column of the same name, the **right** value wins.

  ```python
  >>> listorm.join([{'id': 1, 'v': 'left'}], [{'id': 1, 'v': 'right'}], on='id')
  [{'id': 1, 'v': 'right'}]
  ```

- A key value that appears several times on both sides gives every combination.
- Rows that lack the key column are treated as having the key `()`. Such rows on the left are joined with such rows on the right.
- Result order follows the keys in order of first appearance: the left list's keys for `inner`, `left` and `outer` (in `outer`, keys found only on the right come last), the right list's keys for `right`. Rows with the same key end up next to each other, so the result is not always in the original row order.

  ```python
  >>> listorm.values(listorm.join(orders, users, on='name', how='left'), 'name', 'item')
  [('Ann', 'desk'), ('Ann', 'chair'), ('Cid', 'lamp'), ('Zed', 'lamp')]
  >>> listorm.values(listorm.join(users[:3], orders[::-1], on='name', how='right'), 'name', 'item')
  [('Zed', 'lamp'), ('Ann', 'chair'), ('Ann', 'desk'), ('Cid', 'lamp')]
  ```

- Without `on` and without both `left_on` and `right_on`, `ValueError` is raised. An unknown `how` raises `ValueError`.
- A left join is a simple way to lay new columns over some rows of a list: `join(saved, patches, on='id', how='left')`.

### `product`

```text
product(records1, records2) -> generator of dict
```

Cross join: every row of `records1` combined with every row of `records2`. It is a generator; wrap it in `list()` if you need a list. On a shared key the second row's value wins.

```python
>>> list(listorm.product([{'size': 'S'}, {'size': 'M'}], [{'color': 'red'}, {'color': 'blue'}]))
[{'size': 'S', 'color': 'red'}, {'size': 'S', 'color': 'blue'}, {'size': 'M', 'color': 'red'}, {'size': 'M', 'color': 'blue'}]
```

### `diff`

```text
diff(records1, records2, pk, targets=('create', 'delete', 'update')) -> Changes
```

Compares an old list (`records1`) with a new list (`records2`) by primary key and reports what was added, deleted and updated.

| Parameter | Meaning |
|---|---|
| `pk` | key column(s): one name or a list. `None` uses all columns as the key |
| `targets` | which kinds of change to report: any of `'create'`, `'delete'`, `'update'` |

Returns a named tuple `Changes(added, deleted, updated)`. Each field is a list of named tuples:

| Element | Fields |
|---|---|
| `Added` | `pk`, `rows` (the new row; one dict, despite the name) |
| `Deleted` | `pk`, `rows` (the old row) |
| `Updated` | `pk`, `before`, `after`, `where` (list of the columns whose values differ) |

`pk` is the bare value for a single key column and a tuple for several.

```python
>>> old = [{'id': 1, 'name': 'Ann', 'age': 31}, {'id': 2, 'name': 'Bob', 'age': 45}, {'id': 3, 'name': 'Cid', 'age': 27}]
>>> new = [{'id': 2, 'name': 'Bob', 'age': 46}, {'id': 3, 'name': 'Cid', 'age': 27}, {'id': 4, 'name': 'Dee', 'age': 38}]
>>> changes = listorm.diff(old, new, 'id')
>>> changes.added
[Added(pk=4, rows={'id': 4, 'name': 'Dee', 'age': 38})]
>>> changes.deleted
[Deleted(pk=1, rows={'id': 1, 'name': 'Ann', 'age': 31})]
>>> changes.updated
[Updated(pk=2, before={'id': 2, 'name': 'Bob', 'age': 45}, after={'id': 2, 'name': 'Bob', 'age': 46}, where=['age'])]
>>> for u in changes.updated:
...     for column in u.where:
...         print(u.pk, column, u.before[column], '->', u.after[column])
2 age 45 -> 46
>>> listorm.diff(old, new, 'id', targets='create')
Changes(added=[Added(pk=4, rows={'id': 4, 'name': 'Dee', 'age': 38})], deleted=[], updated=[])
```

Notes:

- Only columns that both rows have are compared. A column added or removed between the two versions is not reported as an update.
- The key must be unique within each list, or `listorm.UniqueConstraintError` is raised.

  ```python
  >>> listorm.diff(old + old, new, 'id')
  Traceback (most recent call last):
      ...
  listorm.exceptions.UniqueConstraintError: the pk values of records1 is not uniques ('id',)
  ```

- With `pk=None` the whole row is the key, so a changed row shows up as one deletion plus one addition and `updated` stays empty.
- Values are compared with `!=`. `1` and `'1'` differ; convert types first when one side comes from a CSV file.
- Empty lists are accepted.

### `merge`

```text
merge(records1, records2, uniques=None, mode=('create', 'update'), append=True, with_count=False) -> list[dict]
```

Applies the rows of `records2` to the base list `records1`, matching rows by the key column(s) `uniques`. Returns the merged list; `records1` is not changed.

| Parameter | Meaning |
|---|---|
| `uniques` | key column(s): one name or a list. `None` uses all columns as the key |
| `mode` | one of, or a tuple of: `'create'` (add rows whose key is not in `records1`), `'update'` (replace values of rows whose key is in both and that differ), `'delete'` (remove rows of `records1` whose key is not in `records2`) |
| `append` | `True` (default): created rows go to the end. `False`: to the front |
| `with_count` | `True`: return `(records, count)` where `count` is the number of rows created, updated and deleted |

```python
>>> for r in listorm.merge(old, new, 'id'): print(r)
{'id': 1, 'name': 'Ann', 'age': 31}
{'id': 2, 'name': 'Bob', 'age': 46}
{'id': 3, 'name': 'Cid', 'age': 27}
{'id': 4, 'name': 'Dee', 'age': 38}
>>> listorm.values(listorm.merge(old, new, 'id', mode='create'), 'id', 'age')
[(1, 31), (2, 45), (3, 27), (4, 38)]
>>> listorm.values(listorm.merge(old, new, 'id', mode='update'), 'id', 'age')
[(1, 31), (2, 46), (3, 27)]
>>> listorm.values(listorm.merge(old, new, 'id', mode=('create', 'update', 'delete')), 'id', 'age')
[(2, 46), (3, 27), (4, 38)]
>>> listorm.values(listorm.merge(old, new, 'id', append=False), 'id')
[4, 1, 2, 3]
>>> listorm.merge(old, new, 'id', with_count=True)[1]
2
```

Notes:

- An update lays the `records2` row over the `records1` row. Columns that only the old row has are kept, so `records2` rows may be partial:

  ```python
  >>> listorm.merge(old, [{'id': 1, 'age': 99}], 'id')[0]
  {'id': 1, 'name': 'Ann', 'age': 99}
  ```

- A row counts as updated only when a column that **both** rows have differs. A `records2` row that merely carries an extra column does not update anything.
- The key must be unique within each list (`UniqueConstraintError`).
- Without `uniques` the whole row is the key: every changed row is added as a new row and nothing is updated.
- When there is nothing to apply, `records1` itself is returned (the same list object, not a copy).
- The function's docstring says `append` defaults to `False`. The real default is `True` (new rows at the end). [`Listorm.merge`](listorm-class.md#merge) is the one that defaults to `append=False`.
- [`insert_csv`](io.md#insert_csv) and [`insert_excel`](io.md#insert_excel) are `merge` applied to a file.
