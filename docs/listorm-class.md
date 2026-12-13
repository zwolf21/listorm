# The Listorm class

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

[Home](index.md) | [Conventions](conventions.md) | [Row functions](row.md) | [Records functions](records.md) | **Listorm class** | [File I/O](io.md) | [Recipes and gotchas](recipes.md)

`Listorm` wraps a list of dicts and offers the [records functions](records.md) as chainable methods.

```python
>>> from listorm import Listorm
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
>>> ls = Listorm(users)
>>> ls.filter(lambda dept: dept == 'dev').orderby('-age').select('name', 'age').values('name')
['Eve', 'Ann', 'Cid']
```

- [Creating a Listorm](#creating-a-listorm)
- [It is a list](#it-is-a-list)
- [Differences from the function API](#differences-from-the-function-api)
- Methods that return a `Listorm`: [`filter`](#filter), [`select`](#select), [`drop_column`](#drop_column), [`add_column`](#add_column), [`update`](#update), [`rename`](#rename), [`explode`](#explode), [`distinct`](#distinct), [`orderby`](#orderby), [`groupby`](#groupby), [`join`](#join), [`merge`](#merge), [`set_number_type`](#set_number_type)
- Methods and properties that return plain values: [`values`](#values), [`values_count`](#values_count), [`exists`](#exists), [`count`](#count), [`first`](#first), [`last`](#last), [`max`](#max), [`min`](#min), [`get_changes`](#get_changes)
- Output: [`print`](#print), [`to_csv`](#to_csv), [`to_excel`](#to_excel), [`from_csv`](#from_csv)
- [Which methods keep `uniques` and `fill_value`](#which-methods-keep-uniques-and-fill_value)
- [Internal methods](#internal-methods)
- [Exceptions](#exceptions)

Methods accept column names unpacked (`ls.select('name', 'age')`) or as one list (`ls.select(['name', 'age'])`), like the functions. Callbacks follow [the same rules](conventions.md#callbacks-receive-columns-by-parameter-name).

## Creating a Listorm

### `Listorm`

```text
Listorm(records, uniques=None, fill_missed=True, fill_value=None)
```

| Parameter | Meaning |
|---|---|
| `records` | any iterable of dicts |
| `uniques` | column name or list of names that must be unique together. Checked once, at construction |
| `fill_missed` | `True` (default): every row gets every key that appears in any row (as [`fillmissed`](records.md#fillmissed)). `False`: rows are kept as they are |
| `fill_value` | value for the keys added by `fill_missed`, default `None` |

```python
>>> mixed = [{'kind': 'sale', 'amount': 5}, {'kind': 'refund', 'amount': 2}, {'note': 'x'}]
>>> Listorm(mixed).print()
{'kind': 'sale', 'amount': 5, 'note': None}
{'kind': 'refund', 'amount': 2, 'note': None}
{'note': 'x', 'kind': None, 'amount': None}
>>> Listorm(mixed, fill_value='')[2]
{'note': 'x', 'kind': '', 'amount': ''}
>>> Listorm(mixed, fill_missed=False)[2]
{'note': 'x'}
```

A duplicate in `uniques`, or a row that lacks one of the `uniques` columns, raises [`UniqueConstraintError`](#uniqueconstrainterror).

```python
>>> Listorm(users, uniques='name').uniques
('name',)
>>> Listorm(users, uniques='dept')
Traceback (most recent call last):
    ...
listorm.exceptions.UniqueConstraintError: ...
```

Notes:

- With `fill_missed=True` the rows are copied (new dicts). With `fill_missed=False` the `Listorm` holds the dicts you passed in.
- `uniques` is not enforced after construction. `append` and `extend` do not check it.
- The top-level readers [`listorm.read_csv`](io.md#read_csv) and [`listorm.read_excel`](io.md#read_excel) return a `Listorm`.

## It is a list

`Listorm` subclasses `collections.UserList`. `len()`, indexing, iteration, `in`, `==` against a plain list, and the list methods `append`, `extend`, `insert`, `pop`, `remove`, `clear`, `copy`, `index`, `reverse` and `sort` work as on a list. The plain list is in `.data`.

```python
>>> len(ls), ls[0]['name'], ls == users
(5, 'Ann', True)
>>> type(ls.data).__name__
'list'
```

Three things differ from a plain list:

- `count` is a property (the number of rows), not the `list.count(item)` method.
- A slice, `copy()` and `+` build a new `Listorm` with default settings: missing keys are filled again and `uniques` is dropped.

  ```python
  >>> type(ls[1:3]).__name__, ls[1:3].count
  ('Listorm', 2)
  >>> (ls + orders)[-1]
  {'name': 'Zed', 'item': 'lamp', 'qty': 1, 'dept': None, 'age': None, 'city': None}
  ```

- A `Listorm` can be passed to every [records function](records.md) and to [`write_csv`](io.md#write_csv) / [`write_excel`](io.md#write_excel). The functions return plain lists. For `json.dump`, pass `ls.data`.

  ```python
  >>> listorm.asdict(ls, 'name', select=['age'])
  {'Ann': 31, 'Bob': 45, 'Cid': 27, 'Dee': 38, 'Eve': 45}
  ```

## Differences from the function API

| Function | Method | Difference |
|---|---|---|
| `where(records, fn)` | `ls.filter(fn)` | different name |
| `drop(records, *keys)` | `ls.drop_column(*columns)` | different name |
| `join(left, right, on=...)` | `ls.join(other, left_on=, right_on=, how=)` | no `on` parameter; keys default to `uniques`; unmatched rows are padded with `fill_value` |
| `merge(a, b, uniques, append=True)` | `ls.merge(other, pk=, append=False)` | key parameter is `pk`; new rows go to the **front** by default; no `with_count` |
| `diff(a, b, pk)` | `ls.get_changes(other, pk=)` | `other` must be a `Listorm`; empty lists are rejected |
| `set_number_format` | `ls.set_number_type` | different name |
| `asdict`, `asgroup`, `set_enumerate`, `fillmissed`, `get_allkeys`, `is_unique`, `set_index`, `product` | none | call the function with the `Listorm` as the first argument |
| `values`, `values_count` | same names | return a plain `list` / `dict`, not a `Listorm` |

## Methods that return a Listorm

### `filter`

```text
ls.filter(where) -> Listorm
```

Keeps the rows for which the [`where` callback](conventions.md#where-callbacks) is true. The rows are the same dict objects, not copies.

```python
>>> ls.filter(lambda age: age > 40).values('name')
['Bob', 'Eve']
>>> ls.filter(lambda age: age > 40)[0] is ls[1]
True
```

### `select`

```text
ls.select(*columns, excludes=None, where=None, strict=False) -> Listorm
```

Picks columns and filters rows. Same as [`select`](records.md#select). `strict` is **New in 1.3.7**.

```python
>>> ls.select('name', 'age', where=lambda age: age > 40)
[{'name': 'Bob', 'age': 45}, {'name': 'Eve', 'age': 45}]
>>> ls.select(excludes=['age', 'city'])[0]
{'name': 'Ann', 'dept': 'dev'}
>>> ls.select('name', 'nope', strict=True)
Traceback (most recent call last):
    ...
KeyError: "no such keys: ['nope']"
```

Because a `Listorm` fills missing keys when it is built, `strict=True` only catches a column that no row has. A column that some of the original rows lacked is present (as `fill_value`) and passes.

### `drop_column`

```text
ls.drop_column(*columns) -> Listorm
```

Removes columns.

```python
>>> ls.drop_column('age', 'city')[:2]
[{'name': 'Ann', 'dept': 'dev'}, {'name': 'Bob', 'dept': 'ops'}]
```

### `add_column`

```text
ls.add_column(**keymap) -> Listorm
ls.add_column(keymap={...}) -> Listorm
```

Adds columns from constants or [value callbacks](conventions.md#value-callbacks). Same as [`add_column`](records.md#add_column).

```python
>>> ls.add_column(senior=lambda age: age >= 40, source='hr')[:2]
[{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'senior': False, 'source': 'hr'}, {'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima', 'senior': True, 'source': 'hr'}]
```

### `update`

```text
ls.update(where=None, **updatemap) -> Listorm
ls.update(updatemap={...}, where=None) -> Listorm
```

Changes values of existing columns in the rows selected by `where`. Same as [`update`](records.md#update): it cannot create a column, and falsy constants are ignored.

```python
>>> ls.update(age=lambda age: age + 1, where=lambda dept: dept == 'dev').values('name', 'age')
[('Ann', 32), ('Bob', 45), ('Cid', 28), ('Dee', 38), ('Eve', 46)]
>>> ls.update(dept={'dev': 'Development', 'ops': 'Operations'}).values('dept')[:2]
['Development', 'Operations']
```

### `rename`

```text
ls.rename(**renamemap) -> Listorm
ls.rename(renamemap={...}) -> Listorm
```

Renames columns, `old=new`.

```python
>>> ls.rename(name='who', city='town')[0]
{'who': 'Ann', 'dept': 'dev', 'age': 31, 'town': 'Oslo'}
```

### `explode`

```text
ls.explode(key, *, index=None, start=1, unpack=False, keep_empty=False) -> Listorm
```

**New in 1.3.7.** Spreads a list column into rows. Same as [`explode`](records.md#explode).

```python
>>> posts = Listorm([{'id': 1, 'tags': ['a', 'b']}, {'id': 2, 'tags': []}])
>>> posts.explode('tags', index='n')
[{'id': 1, 'tags': 'a', 'n': 1}, {'id': 1, 'tags': 'b', 'n': 2}]
```

`explode` keeps `uniques`. If the unique columns repeat after exploding, which is the normal outcome, `UniqueConstraintError` is raised. Explode with the function and wrap the result instead:

```python
>>> keyed = Listorm([{'id': 1, 'tags': ['a', 'b']}], uniques='id')
>>> keyed.explode('tags')
Traceback (most recent call last):
    ...
listorm.exceptions.UniqueConstraintError: ...
>>> Listorm(listorm.explode(keyed, 'tags'), uniques=['id', 'tags']).count
2
```

### `distinct`

```text
ls.distinct(*columns, keep_first=True, singles=False) -> Listorm
```

Removes rows with duplicate values in `columns`. Same as [`distinct`](records.md#distinct).

```python
>>> ls.distinct('dept').values('name')
['Ann', 'Bob']
>>> ls.distinct('dept', 'city').count
4
>>> ls.distinct('city', singles=True).values('name')
['Dee']
```

### `orderby`

```text
ls.orderby(*sortkeys) -> Listorm
```

Sorts rows. A leading `-` means descending; a callback returns the sort value. Same as [`orderby`](records.md#orderby).

```python
>>> ls.orderby('dept', '-age').values('name')
['Eve', 'Ann', 'Cid', 'Bob', 'Dee']
>>> ls.orderby(lambda age: -age).values('name')
['Bob', 'Eve', 'Dee', 'Ann', 'Cid']
```

The docstring example `ls.orderby(userTable, 'location', '-age')` passes the table by mistake. Do not pass the records; the correct call is `ls.orderby('location', '-age')`.

### `groupby`

```text
ls.groupby(*columns, renames=None, groupset_name=None, **aggset) -> Listorm
ls.groupby(columns, aggset={...}, renames=None, groupset_name=None) -> Listorm
```

Groups and aggregates. Same as [`groupby`](records.md#groupby); a function as a grouping key raises `TypeError` (**New in 1.3.7**).

```python
>>> ls.groupby('dept', age=sum, name=len, renames={'age': 'age_sum', 'name': 'n'})
[{'dept': 'dev', 'age_sum': 103, 'n': 3}, {'dept': 'ops', 'age_sum': 83, 'n': 2}]
```

### `join`

```text
ls.join(other, left_on=None, right_on=None, how='inner') -> Listorm
```

Joins with another `Listorm` or a plain list of dicts.

| Parameter | Meaning |
|---|---|
| `left_on` | key column(s) of `ls`. Default: `ls.uniques` |
| `right_on` | key column(s) of `other`. Default: `other.uniques` if `other` is a `Listorm` that has them, otherwise the same as `left_on` |
| `how` | `'inner'` (default), `'left'`, `'right'`, `'outer'` |

There is no `on` parameter. When the key has the same name on both sides, pass only `left_on`.

```python
>>> ls.join(orders, left_on='name').values('name', 'item')
[('Ann', 'desk'), ('Ann', 'chair'), ('Cid', 'lamp')]
```

Unlike the [`join`](records.md#join) function, the result is padded: unmatched rows get the missing columns with `fill_value`.

```python
>>> for r in Listorm(users[:3], fill_value='-').join(orders, left_on='name', how='outer'): print(r)
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'item': 'desk', 'qty': 1}
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'item': 'chair', 'qty': 4}
{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima', 'item': '-', 'qty': '-'}
{'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo', 'item': 'lamp', 'qty': 2}
{'name': 'Zed', 'item': 'lamp', 'qty': 1, 'dept': '-', 'age': '-', 'city': '-'}
```

Notes:

- With no key at all (no `left_on` and no `uniques`), `listorm.exceptions.JoinKeyDoesNotExists` is raised.

  ```python
  >>> ls.join(orders)
  Traceback (most recent call last):
      ...
  listorm.exceptions.JoinKeyDoesNotExists: on:None, right_on:None must be specified
  ```

- If both sides are `Listorm` objects with **different** `uniques`, the defaults join `ls.uniques` against `other.uniques`, which usually matches nothing and returns an empty result without an error. Pass `left_on` and `right_on` explicitly in that case.

  ```python
  >>> people = Listorm(users, uniques='name')
  >>> lines = Listorm(orders, uniques=['name', 'item'])
  >>> people.join(lines).count
  0
  >>> people.join(lines, right_on='name').count
  3
  ```

### `merge`

```text
ls.merge(other, pk=None, mode=('create', 'update'), append=False) -> Listorm
```

Applies the rows of `other` to `ls`, matching by `pk`. Same logic as the [`merge`](records.md#merge) function, with two differences: the key parameter is called `pk`, and **`append` defaults to `False`**, so created rows go to the front.

```python
>>> old = Listorm([{'id': 1, 'name': 'Ann', 'age': 31}, {'id': 2, 'name': 'Bob', 'age': 45}])
>>> new = [{'id': 2, 'name': 'Bob', 'age': 46}, {'id': 3, 'name': 'Cid', 'age': 27}]
>>> old.merge(new, pk='id').values('id', 'age')
[(3, 27), (1, 31), (2, 46)]
>>> old.merge(new, pk='id', append=True).values('id', 'age')
[(1, 31), (2, 46), (3, 27)]
>>> old.merge(new, pk='id', mode=('create', 'update', 'delete')).values('id', 'age')
[(3, 27), (2, 46)]
```

When `pk` is omitted, `ls.uniques` is used, then `other.uniques`. If `ls` has no `uniques` and `other` is a plain list, that lookup fails with `AttributeError`; if neither has `uniques`, `ValueError` is raised. Passing `pk` is the safe form.

### `set_number_type`

```text
ls.set_number_type(**formats) -> Listorm
```

Converts column values to the type of an example value (`0` int, `0.0` float, `''` str). Same as [`set_number_format`](records.md#set_number_format). A value that cannot be converted becomes the example itself.

```python
>>> Listorm([{'price': '1200', 'rate': '0.5', 'memo': 'n/a'}]).set_number_type(price=0, rate=0.0, memo=0)
[{'price': 1200, 'rate': 0.5, 'memo': 0}]
```

## Methods and properties that return plain values

### `values`

```text
ls.values(*columns, flat_one=True) -> list
```

Same as [`values`](records.md#values). One column gives a flat list, several give tuples.

```python
>>> ls.values('name')
['Ann', 'Bob', 'Cid', 'Dee', 'Eve']
>>> ls.values('name', 'age')[:2]
[('Ann', 31), ('Bob', 45)]
```

### `values_count`

```text
ls.values_count(*columns) -> dict
```

```python
>>> ls.values_count('dept')
{'dev': 3, 'ops': 2}
```

### `exists`

Property. `True` when there is at least one row.

### `count`

Property. The number of rows. It is **not** a method: `ls.count()` raises `TypeError`.

### `first`

Property. The first row, or `None` when empty.

### `last`

Property. The last row, or `None` when empty.

```python
>>> ls.exists, ls.count, ls.first['name'], ls.last['name']
(True, 5, 'Ann', 'Eve')
>>> empty = Listorm([])
>>> empty.exists, empty.count, empty.first, empty.last
(False, 0, None, None)
>>> ls.count()
Traceback (most recent call last):
    ...
TypeError: 'int' object is not callable
```

### `max`

```text
ls.max(column)
```

### `min`

```text
ls.min(column)
```

Largest / smallest value of a column.

```python
>>> ls.max('age'), ls.min('age'), ls.max('name')
(45, 27, 'Eve')
```

Falsy values (`None`, `0`, `''`) are skipped before comparing. So `min` never returns `0`, and a column with only falsy values, or an empty `Listorm`, raises `ValueError`. Use `min(ls.values('n'))` when zeros count.

```python
>>> Listorm([{'n': 0}, {'n': 3}, {'n': None}]).min('n')
3
```

### `get_changes`

```text
ls.get_changes(other, pk=None) -> Changes
```

Compares `ls` (old) with `other` (new) and returns the same `Changes(added, deleted, updated)` tuple as [`diff`](records.md#diff).

```python
>>> before = Listorm([{'id': 1, 'age': 31}, {'id': 2, 'age': 45}])
>>> after = Listorm([{'id': 2, 'age': 46}, {'id': 3, 'age': 27}])
>>> changes = before.get_changes(after, pk='id')
>>> changes.added, changes.deleted
([Added(pk=3, rows={'id': 3, 'age': 27})], [Deleted(pk=1, rows={'id': 1, 'age': 31})])
>>> changes.updated
[Updated(pk=2, before={'id': 2, 'age': 45}, after={'id': 2, 'age': 46}, where=['age'])]
```

Stricter than `diff`:

- `other` must be a `Listorm`. A plain list raises `AttributeError`.
- Both must be non-empty, or `ValueError` is raised.
- Without `pk`, both must have the same `uniques`, or `ValueError` is raised.

For plain lists or possibly empty data, call `listorm.diff(a, b, pk)`.

## Output

### `print`

```text
ls.print(nrow=25, **print_kwargs) -> None
```

Prints the first `nrow` rows, one per line. Extra keyword arguments go to the built-in `print`.

```python
>>> ls.select('name', 'age').print(2)
{'name': 'Ann', 'age': 31}
{'name': 'Bob', 'age': 45}
```

### `to_csv`

```text
ls.to_csv(filename=None, fields=None, encoding='utf-8', **csv_kwargs)
```

Writes CSV. Returns the CSV text when `filename` is `None`. See [`write_csv`](io.md#write_csv).

```python
>>> print(ls.select('name', 'age')[:2].to_csv(), end='')
name,age
Ann,31
Bob,45
```

### `to_excel`

```text
ls.to_excel(filename=None, **kwargs)
```

Writes an `.xlsx` file. Returns the file content as `bytes` when `filename` is `None`, otherwise the file name. Keyword arguments (`sheet_name`, `mode`, `image_fields`) go to [`write_excel`](io.md#write_excel).

```python
>>> ls.to_excel('staff.xlsx', sheet_name='staff')
'staff.xlsx'
```

### `from_csv`

```text
Listorm.from_csv(file, uniques=None, encoding='utf-8') -> Listorm
```

Class method. Reads a CSV file into a `Listorm`. All values are strings; see [`read_csv`](io.md#read_csv).

```python
>>> ls.to_csv('staff.csv')
>>> Listorm.from_csv('staff.csv', uniques='name').first
{'name': 'Ann', 'dept': 'dev', 'age': '31', 'city': 'Oslo'}
```

## Which methods keep `uniques` and `fill_value`

The result of a method is a new `Listorm`. Not every method carries the settings over.

| Result keeps | Methods |
|---|---|
| `uniques` and `fill_value` | `add_column`, `explode`, `orderby`, `merge` |
| `uniques` only | `filter` |
| `fill_value` only | `join` |
| neither | `select`, `drop_column`, `rename`, `update`, `distinct`, `groupby`, `set_number_type`, slices, `copy()`, `+` |

```python
>>> keyed = Listorm(users, uniques='name', fill_value='-')
>>> keyed.orderby('age').uniques, keyed.select('name').uniques
(('name',), None)
```

If you rely on `uniques` (for `join`, `merge` or `get_changes` defaults) after a chain, pass the key explicitly or rebuild: `Listorm(result, uniques='name')`.

## Internal methods

These exist on the class but are helpers for the constructor.

### `as_kwargs`

`ls.as_kwargs(**updates)` returns the constructor settings as a dict (`uniques`, `fill_value`, `fill_missed`), with `updates` applied.

```python
>>> keyed.as_kwargs()
{'uniques': ('name',), 'fill_value': '-', 'fill_missed': True}
```

### `check_for_uniques`

`ls.check_for_uniques(records)` is the generator that validates `uniques` during construction.

### `normalize_records`

`ls.normalize_records(records, value)` is `fillmissed(records, value)`.

## Exceptions

### `UniqueConstraintError`

Importable as `listorm.UniqueConstraintError` (also `listorm.exceptions.UniqueConstraintError`). Raised by `Listorm(records, uniques=...)`, and by `diff`, `merge`, `insert_csv` and `insert_excel` when the key is not unique.

### `JoinKeyDoesNotExists`

Only in `listorm.exceptions` (not exported at the top level). Raised by `Listorm.join` when no join key can be determined.

```python
>>> from listorm.exceptions import UniqueConstraintError, JoinKeyDoesNotExists
>>> listorm.UniqueConstraintError is UniqueConstraintError
True
```
