# listorm

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

**Home** | [Conventions](conventions.md) | [Row functions](row.md) | [Records functions](records.md) | [Listorm class](listorm-class.md) | [File I/O](io.md) | [Recipes and gotchas](recipes.md)

listorm is a small Python library for the data shape `[{...}, {...}]`: a list of dicts, and the single dict inside it.

- It gives names to the loops and comprehensions you keep rewriting: select, where, update, order by, group by, join, distinct, explode, diff, merge.
- It never changes its input. Every function returns a new list or dict.
- Callbacks are written against column names: `lambda age: age > 40`, not `lambda row: row['age'] > 40`.

Source: <https://github.com/zwolf21/listorm>. License: MIT.

## Install

```text
pip install listorm
```

Python 3.8 or later. `openpyxl`, `Pillow` and `jsonlines` are installed with it (used by the Excel, image and JSON Lines functions).

Versions 1.0 and later are **not compatible** with 0.x. This documentation covers 1.x only. To stay on the old API: `pip install listorm==0.2.16`.

## The parts

| Part | For | Page |
|---|---|---|
| Row functions | one dict: `addkeys`, `asupdate`, `asdefault`, `asselect`, `asvalues`, `asmap`, ... | [row.md](row.md) |
| Records functions | a list of dicts: `select`, `where`, `values`, `update`, `add_column`, `orderby`, `groupby`, `join`, `explode`, `diff`, `merge`, ... | [records.md](records.md) |
| `Listorm` class | the same operations as chainable methods on a list subclass | [listorm-class.md](listorm-class.md) |
| File I/O | CSV, Excel and JSON Lines readers and writers | [io.md](io.md) |

Everything is imported from the top level: `import listorm` then `listorm.select(...)`, or `from listorm import select, Listorm`.

## A first look

```python
>>> import listorm
>>> users = [
...     {'name': 'Ann', 'dept': 'dev', 'age': 31},
...     {'name': 'Bob', 'dept': 'ops', 'age': 45},
...     {'name': 'Cid', 'dept': 'dev', 'age': 27},
... ]
```

A list of dicts:

```python
>>> listorm.select(users, 'name', 'age', where=lambda dept: dept == 'dev')
[{'name': 'Ann', 'age': 31}, {'name': 'Cid', 'age': 27}]
>>> listorm.values(listorm.orderby(users, '-age'), 'name')
['Bob', 'Ann', 'Cid']
>>> listorm.groupby(users, 'dept', age=max, name=len, renames={'age': 'oldest', 'name': 'n'})
[{'dept': 'dev', 'oldest': 31, 'n': 2}, {'dept': 'ops', 'oldest': 45, 'n': 1}]
```

One dict:

```python
>>> row = listorm.addkeys(users[0], label=lambda name, dept: f'{name}@{dept}')
>>> listorm.asupdate(row, name=str.upper)
{'name': 'ANN', 'dept': 'dev', 'age': 31, 'label': 'Ann@dev'}
```

The class:

```python
>>> from listorm import Listorm
>>> Listorm(users).filter(lambda age: age > 30).orderby('name').values('name')
['Ann', 'Bob']
```

The input is untouched:

```python
>>> users[0]
{'name': 'Ann', 'dept': 'dev', 'age': 31}
```

## Read this first

Three rules explain most of the library. They are described in [Conventions](conventions.md).

1. **Callbacks receive columns by parameter name.** `lambda name, dept: ...` gets the `name` and `dept` values of each row. `lambda **row: ...` gets the whole row.
2. **Arguments can be unpacked or packed.** `select(rows, 'a', 'b')` equals `select(rows, ['a', 'b'])`, and `update(rows, a=1)` equals `update(rows, updatemap={'a': 1})`.
3. **Nothing is changed in place.** Keep the return value.

## Pages

| Page | Contents |
|---|---|
| [Conventions](conventions.md) | terms, immutability, packed and unpacked arguments, the four kinds of callback, constants / dicts / falsy values in maps, what happens with missing keys, helper decorators |
| [Row functions](row.md) | functions for one dict |
| [Records functions](records.md) | functions for a list of dicts |
| [Listorm class](listorm-class.md) | constructor, methods, properties, differences from the function API, exceptions |
| [File I/O](io.md) | `read_csv`, `write_csv`, `insert_csv`, `read_excel`, `write_excel`, `insert_excel`, `read_jsonline` |
| [Recipes and gotchas](recipes.md) | "instead of this loop, write this", worked recipes, and a checklist of surprising behaviour |

## Which function do I need

| Task | One dict | List of dicts |
|---|---|---|
| keep some columns | [`asselect`](row.md#asselect) | [`select`](records.md#select) |
| drop some columns | `asselect(row, excludes=[...])` | [`drop`](records.md#drop) |
| filter rows | | [`where`](records.md#where), `select(where=)` |
| get values out | [`asvalues`](row.md#asvalues) | [`values`](records.md#values) |
| add or overwrite columns, computed from other columns | [`addkeys`](row.md#addkeys) | [`add_column`](records.md#add_column) |
| change values of existing columns | [`asupdate`](row.md#asupdate), [`asmap`](row.md#asmap) | [`update`](records.md#update) |
| fill in missing columns | [`asdefault`](row.md#asdefault) | [`fillmissed`](records.md#fillmissed) |
| rename columns | [`asrename`](row.md#asrename) | [`rename`](records.md#rename) |
| convert strings to numbers | [`asnumformat`](row.md#asnumformat) | [`set_number_format`](records.md#set_number_format) |
| merge two dicts | `addkeys(a, **b)` | |
| list all column names | [`askeys`](row.md#askeys) | [`get_allkeys`](records.md#get_allkeys) |
| sort | | [`orderby`](records.md#orderby) |
| remove duplicates | | [`distinct`](records.md#distinct) |
| check a key is unique | | [`is_unique`](records.md#is_unique) |
| count rows per value | | [`values_count`](records.md#values_count) |
| group and aggregate | | [`groupby`](records.md#groupby) |
| group into a dict of lists | | [`asgroup`](records.md#asgroup) |
| build a lookup dict by key | | [`asdict`](records.md#asdict) |
| number the rows | | [`set_enumerate`](records.md#set_enumerate) |
| turn a list column into rows | | [`explode`](records.md#explode) |
| join two lists by key | | [`join`](records.md#join) |
| every combination of two lists | | [`product`](records.md#product) |
| find what changed between two lists | [`asdiff`](row.md#asdiff) | [`diff`](records.md#diff) |
| apply new and changed rows to a list | | [`merge`](records.md#merge) |
| read / write CSV | | [`read_csv`](io.md#read_csv), [`write_csv`](io.md#write_csv), [`insert_csv`](io.md#insert_csv) |
| read / write Excel | | [`read_excel`](io.md#read_excel), [`write_excel`](io.md#write_excel), [`insert_excel`](io.md#insert_excel) |
| read JSON Lines | | [`read_jsonline`](io.md#read_jsonline) |
| chain several of the above | | [`Listorm`](listorm-class.md) |

## All public names

Every name importable from `listorm` that is defined by the library.

| Name | Kind | One line |
|---|---|---|
| [`Listorm`](listorm-class.md#listorm) | class | list subclass with chainable methods |
| [`UniqueConstraintError`](listorm-class.md#uniqueconstrainterror) | exception | a key that must be unique is not |
| [`add_column`](records.md#add_column) | records | add or overwrite columns |
| [`addkeys`](row.md#addkeys) | row | add or overwrite keys |
| [`aggregate`](records.md#aggregate) | records | reduce `asgroup` output to one row per group |
| [`asdefault`](row.md#asdefault) | row | add keys only where missing |
| [`asdict`](records.md#asdict) | records | lookup dict `key -> values` |
| [`asdiff`](row.md#asdiff) | row | keys whose values differ between two dicts |
| [`asgroup`](records.md#asgroup) | records | dict `key -> list of rows` |
| [`askeys`](row.md#askeys) | row | list of keys, minus some |
| [`asmap`](row.md#asmap) | row | apply functions to values, positionally |
| [`asnumformat`](row.md#asnumformat) | row | convert values to the type of an example |
| [`asrename`](row.md#asrename) | row | rename keys |
| [`asselect`](row.md#asselect) | row | keep or drop keys |
| [`asupdate`](row.md#asupdate) | row | change values of existing keys |
| [`asvalues`](row.md#asvalues) | row | values of some keys as a tuple |
| [`diff`](records.md#diff) | records | added / deleted / updated rows between two lists |
| [`distinct`](records.md#distinct) | records | remove duplicates |
| [`drop`](records.md#drop) | records | remove columns |
| [`explode`](records.md#explode) | records | list column into rows. New in 1.3.7 |
| [`fillmissed`](records.md#fillmissed) | records | give every row every key |
| [`get_allkeys`](records.md#get_allkeys) | records | all keys in order of first appearance |
| [`groupby`](records.md#groupby) | records | group and aggregate |
| [`guess_type`](records.md#guess_type) | records | broken; do not use |
| [`insert_csv`](io.md#insert_csv) | file | merge records into a CSV file by key |
| [`insert_excel`](io.md#insert_excel) | file | merge records into an Excel sheet by key |
| [`is_unique`](records.md#is_unique) | records | whether a key is unique |
| [`join`](records.md#join) | records | SQL-style join |
| [`merge`](records.md#merge) | records | apply created / updated / deleted rows |
| [`number_format`](conventions.md#number_format) | internal | convert one value to the type of an example |
| [`orderby`](records.md#orderby) | records | sort |
| [`pluralize_params`](conventions.md#pluralize_params) | decorator | wrap a single argument value in a tuple |
| [`product`](records.md#product) | records | cross join (generator) |
| [`read_csv`](io.md#read_csv) | file | CSV file to `Listorm` |
| [`read_excel`](io.md#read_excel) | file | Excel sheet to `Listorm` |
| [`read_jsonline`](io.md#read_jsonline) | file | JSON Lines file to list |
| [`reduce_args`](conventions.md#reduce_args) | decorator | accept column names unpacked or as a list |
| [`reduce_args_count`](conventions.md#reduce_args_count) | internal | call with as many arguments as the callback takes |
| [`reduce_callback`](conventions.md#reduce_callback) | internal | apply one map value to one row |
| [`reduce_kwargs`](conventions.md#reduce_kwargs) | decorator | accept a map as keyword arguments or as a dict |
| [`reduce_where`](conventions.md#reduce_where) | internal | call a `where` callback on one row |
| [`rename`](records.md#rename) | records | rename columns |
| [`select`](records.md#select) | records | pick columns and filter rows |
| [`set_enumerate`](records.md#set_enumerate) | records | add a running number column |
| [`set_index`](records.md#set_index) | records | `(key, row)` pairs |
| [`set_number_format`](records.md#set_number_format) | records | convert columns to the type of an example |
| [`update`](records.md#update) | records | change values of existing columns |
| [`values`](records.md#values) | records | column values as a list |
| [`values_count`](records.md#values_count) | records | count rows per value |
| [`where`](records.md#where) | records | filter rows without copying. New in 1.3.7 |
| [`write_csv`](io.md#write_csv) | file | records to CSV text or file |
| [`write_excel`](io.md#write_excel) | file | records to an Excel file or bytes |

The package defines no `__all__`. `from listorm import *` therefore also imports the submodules (`api`, `core`, `utils`, `exceptions`, ...) and some standard-library names the package uses (`List`, `Dict`, `Tuple`, `Callable`, `Text`, `Any`, `abc`, `namedtuple`, `tee`). Prefer `import listorm` or explicit imports.

`listorm.exceptions` also holds [`JoinKeyDoesNotExists`](listorm-class.md#joinkeydoesnotexists), which is not exported at the top level.

## Versions

**New in 1.3.7**

- [`where(records, fn)`](records.md#where): filter without copying rows.
- [`explode(records, key, ...)`](records.md#explode) and [`Listorm.explode`](listorm-class.md#explode): spread a list column into rows.
- `strict=True` on [`select`](records.md#select), [`asselect`](row.md#asselect) and [`Listorm.select`](listorm-class.md#select): raise `KeyError` for a column a row does not have.
- [`groupby`](records.md#groupby) raises `TypeError` when a function is given as a grouping key (it used to put every row into one group).
- [`asmap`](row.md#asmap) accepts built-in functions and methods such as `str.strip`.

On 1.3.6 these names and options do not exist: `where` and `explode` raise `AttributeError`, and `strict=` raises `TypeError`.

**0.x**

The 0.x API (`Scheme`, `add_columns`, `apply_row`, `column_values`, `row_values`, `top`, ...) was replaced in 1.0. Code written for 0.x does not run on 1.x. Install `listorm==0.2.16` to keep using it.
