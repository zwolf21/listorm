# listorm

Helpers for a list of dicts, and for the single dict inside it: select, where, update, order by, group by, join, distinct, explode, diff, merge, plus CSV / Excel / JSON Lines readers and writers.

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

- It replaces the loops, comprehensions and `row[k] = v` code you keep rewriting for `[{...}, {...}]` data.
- It never changes its input. Every function returns a new list or dict.
- Callbacks are written against column names: `lambda age: age > 40`, not `lambda row: row['age'] > 40`.

Full documentation: [docs/index.md](https://github.com/zwolf21/listorm/blob/master/docs/index.md)

## Install

```text
pip install listorm
```

Python 3.8 or later. `openpyxl`, `Pillow` and `jsonlines` are installed with it.

**0.x users:** versions 1.0 and later are not compatible with 0.x, and this page documents 1.x only. To keep the old API, install `pip install listorm==0.2.16`.

## Quick tour

```python
>>> import listorm
>>> users = [
...     {'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'},
...     {'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'},
...     {'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo'},
...     {'name': 'Dee', 'dept': 'ops', 'age': 38, 'city': 'Kyiv'},
... ]
>>> orders = [
...     {'name': 'Ann', 'item': 'desk', 'qty': 1},
...     {'name': 'Cid', 'item': 'lamp', 'qty': 2},
...     {'name': 'Ann', 'item': 'chair', 'qty': 4},
... ]
```

### Functions for a list of dicts

Pick columns and filter rows. The callback receives the columns named by its parameters.

```python
>>> listorm.select(users, 'name', 'age', where=lambda dept, age: dept == 'dev' and age > 30)
[{'name': 'Ann', 'age': 31}]
>>> listorm.values(users, 'name')
['Ann', 'Bob', 'Cid', 'Dee']
>>> listorm.values(listorm.where(users, lambda city: city == 'Oslo'), 'name', 'age')
[('Ann', 31), ('Cid', 27)]
```

Add columns, change values. Column names can be keyword arguments or one dict (`keymap={...}`, `updatemap={...}`).

```python
>>> rows = listorm.add_column(users, senior=lambda age: age >= 40)
>>> rows = listorm.update(rows, name=str.upper, where=lambda senior: senior)
>>> listorm.values(rows, 'name', 'senior')
[('Ann', False), ('BOB', True), ('Cid', False), ('Dee', False)]
```

Sort, deduplicate, count, group.

```python
>>> listorm.values(listorm.orderby(users, 'dept', '-age'), 'name')
['Ann', 'Cid', 'Bob', 'Dee']
>>> listorm.values(listorm.distinct(users, 'city'), 'city')
['Oslo', 'Lima', 'Kyiv']
>>> listorm.values_count(users, 'dept')
{'dev': 2, 'ops': 2}
>>> listorm.groupby(users, 'dept', age=sum, name=len, renames={'age': 'age_sum', 'name': 'n'})
[{'dept': 'dev', 'age_sum': 58, 'n': 2}, {'dept': 'ops', 'age_sum': 83, 'n': 2}]
```

Join two lists, turn a list column into rows, build a lookup dict.

```python
>>> for row in listorm.join(listorm.select(users, 'name', 'dept'), orders, on='name', how='left'): print(row)
{'name': 'Ann', 'dept': 'dev', 'item': 'desk', 'qty': 1}
{'name': 'Ann', 'dept': 'dev', 'item': 'chair', 'qty': 4}
{'name': 'Bob', 'dept': 'ops'}
{'name': 'Cid', 'dept': 'dev', 'item': 'lamp', 'qty': 2}
{'name': 'Dee', 'dept': 'ops'}
>>> posts = [{'id': 1, 'tags': ['a', 'b']}, {'id': 2, 'tags': []}]
>>> listorm.explode(posts, 'tags', index='n')
[{'id': 1, 'tags': 'a', 'n': 1}, {'id': 1, 'tags': 'b', 'n': 2}]
>>> listorm.asdict(users, 'name', select=['age'])
{'Ann': 31, 'Bob': 45, 'Cid': 27, 'Dee': 38}
```

Compare and merge two versions of a list.

```python
>>> old = [{'id': 1, 'price': 10}, {'id': 2, 'price': 20}]
>>> new = [{'id': 2, 'price': 25}, {'id': 3, 'price': 30}]
>>> changes = listorm.diff(old, new, 'id')
>>> [a.pk for a in changes.added], [d.pk for d in changes.deleted], [(u.pk, u.where) for u in changes.updated]
([3], [1], [(2, ['price'])])
>>> listorm.merge(old, new, 'id')
[{'id': 1, 'price': 10}, {'id': 2, 'price': 25}, {'id': 3, 'price': 30}]
```

### Functions for one dict

Use these where you would write `row[k] = v`, `row.update(...)`, `row.setdefault(...)` or `{**a, **b}`. Each returns a new dict.

```python
>>> row = {'title': ' Desk lamp ', 'price': '1200', 'id': 7}
>>> row = listorm.asdefault(row, currency='EUR', tags=[])                   # add keys only where missing
>>> row = listorm.addkeys(row, url=lambda id: f'https://example.com/{id}')   # add or overwrite, computed
>>> row = listorm.asupdate(row, title=str.strip, price=int)                 # change existing values
>>> listorm.asselect(row, 'id', 'title', 'price', 'currency', 'tags', 'url') # fix columns and order
{'id': 7, 'title': 'Desk lamp', 'price': 1200, 'currency': 'EUR', 'tags': [], 'url': 'https://example.com/7'}
>>> listorm.asvalues(row, 'id', 'price')
(7, 1200)
>>> listorm.asmap({'a': ' x ', 'b': ' y'}, a=str.strip, b=str.strip)
{'a': 'x', 'b': 'y'}
```

### The Listorm class

The same operations as chainable methods on a list subclass.

```python
>>> from listorm import Listorm
>>> ls = Listorm(users)
>>> ls.filter(lambda age: age > 30).orderby('-age').select('name', 'age')
[{'name': 'Bob', 'age': 45}, {'name': 'Dee', 'age': 38}, {'name': 'Ann', 'age': 31}]
>>> ls.count, ls.first['name'], ls.max('age')
(4, 'Ann', 45)
>>> ls.join(orders, left_on='name', how='left').select('name', 'item').values('item')
['desk', 'chair', None, 'lamp', None]
```

### Files

```python
>>> listorm.write_csv(users, 'users.csv')
>>> listorm.read_csv('users.csv').first            # CSV values come back as strings
{'name': 'Ann', 'dept': 'dev', 'age': '31', 'city': 'Oslo'}
>>> listorm.write_excel(users, 'users.xlsx')
'users.xlsx'
>>> listorm.read_excel('users.xlsx').values('name', 'age')
[('Ann', 31), ('Bob', 45), ('Cid', 27), ('Dee', 38)]
>>> listorm.insert_excel([{'name': 'Eve', 'dept': 'dev', 'age': 45, 'city': 'Lima'}], 'users.xlsx', uniques='name')
1
>>> ls.to_csv('copy.csv')
```

`insert_excel` and `insert_csv` merge rows into an existing file by key. `read_jsonline(path)` reads a JSON Lines file into a list.

## Callbacks

A callback receives the **columns named by its parameters**, not the row.

```python
>>> listorm.add_column(users[:1], label=lambda name, dept: f'{name}@{dept}')
[{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo', 'label': 'Ann@dev'}]
>>> listorm.where(users, lambda **row: row['age'] > 40)        # **row receives the whole row
[{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'}]
```

In `update` / `asupdate`, a function whose parameter is not a column name (`str.upper`, `int`, `lambda value: ...`) receives the current value of the column. `groupby` functions receive the list of values of the group. Details: [Conventions](https://github.com/zwolf21/listorm/blob/master/docs/conventions.md).

## Which function do I need

| Task | One dict | List of dicts |
|---|---|---|
| keep / drop columns | `asselect` | `select`, `drop` |
| filter rows | | `where`, `select(where=)` |
| get values out | `asvalues` | `values` |
| add or overwrite columns | `addkeys` | `add_column` |
| change existing values | `asupdate`, `asmap` | `update` |
| fill in missing columns | `asdefault` | `fillmissed` |
| rename columns | `asrename` | `rename` |
| convert strings to numbers | `asnumformat` | `set_number_format` |
| merge two dicts | `addkeys(a, **b)` | |
| list column names | `askeys` | `get_allkeys` |
| sort | | `orderby` |
| remove duplicates, check uniqueness | | `distinct`, `is_unique` |
| count, group, aggregate | | `values_count`, `groupby`, `asgroup` |
| lookup dict by key | | `asdict` |
| number the rows | | `set_enumerate` |
| list column into rows | | `explode` |
| join, cross join | | `join`, `product` |
| what changed, apply changes | `asdiff` | `diff`, `merge` |
| CSV | | `read_csv`, `write_csv`, `insert_csv` |
| Excel | | `read_excel`, `write_excel`, `insert_excel` |
| JSON Lines | | `read_jsonline` |
| method chaining | | `Listorm` |

## Things to know before you start

- Keep the return value. `listorm.add_column(rows, x=1)` on its own line does nothing.
- `update` / `asupdate` only change existing columns and ignore falsy constants (`0`, `''`, `None`). Use `add_column` / `addkeys` to create a column or to set such a value.
- A `dict` passed as a value in `update(rows, col={...})` or `add_column` is a lookup table for the current value, not a value to store.
- `select` and `values` skip a column that a row does not have; they do not fill `None`. Pass `strict=True` to `select` to get a `KeyError` instead.
- Column names can be passed unpacked (`select(rows, 'a', 'b')`) or as a list (`select(rows, ['a', 'b'])`). Options after them must be keywords.
- The `join` function leaves unmatched rows without the other side's columns; `Listorm.join` pads them.
- `read_csv` returns strings for every value. `write_excel` replaces the whole workbook unless `mode='append'`.

The full list is in [Recipes and gotchas](https://github.com/zwolf21/listorm/blob/master/docs/recipes.md#gotchas).

## Documentation

| Page | Contents |
|---|---|
| [Overview](https://github.com/zwolf21/listorm/blob/master/docs/index.md) | table of contents, index of every public name |
| [Conventions](https://github.com/zwolf21/listorm/blob/master/docs/conventions.md) | callbacks, packed and unpacked arguments, missing keys |
| [Row functions](https://github.com/zwolf21/listorm/blob/master/docs/row.md) | `addkeys`, `asupdate`, `asdefault`, `asselect`, `asvalues`, `asmap`, ... |
| [Records functions](https://github.com/zwolf21/listorm/blob/master/docs/records.md) | `select`, `where`, `update`, `orderby`, `groupby`, `join`, `explode`, `diff`, `merge`, ... |
| [Listorm class](https://github.com/zwolf21/listorm/blob/master/docs/listorm-class.md) | constructor, methods, differences from the functions |
| [File I/O](https://github.com/zwolf21/listorm/blob/master/docs/io.md) | CSV, Excel, JSON Lines |
| [Recipes and gotchas](https://github.com/zwolf21/listorm/blob/master/docs/recipes.md) | common tasks, "instead of this loop", surprising behaviour |

## New in 1.3.9

- `aggregate(records, col=fn, ...)` totals a whole list: a plain list is one group, aggregate columns can be keywords, an empty list gives each function `[]` (no `IndexError`), and with no `keys` the first row is no longer copied into the result. `groupby` is unchanged.

## New in 1.3.8

- Faster row functions: a callable's signature is looked up once and cached (`add_column`, `where`, `groupby` and the argument decorators used to call `inspect.signature` for every row). On 10,000 rows this took a real report from 3.8 s to 1.4 s. Behaviour is unchanged.

## New in 1.3.7

- `where(records, fn)`: filter rows without copying them.
- `explode(records, key, index=, unpack=, keep_empty=)` and `Listorm.explode`: spread a list column into rows.
- `strict=True` on `select`, `asselect` and `Listorm.select`: raise `KeyError` for a missing column.
- `groupby` raises `TypeError` when a function is passed as a grouping key.
- `asmap` accepts built-in functions and methods such as `str.strip`.

## License

MIT
