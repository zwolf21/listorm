# Recipes and gotchas

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

[Home](index.md) | [Conventions](conventions.md) | [Row functions](row.md) | [Records functions](records.md) | [Listorm class](listorm-class.md) | [File I/O](io.md) | **Recipes and gotchas**

- [Instead of a loop](#instead-of-a-loop)
- [Recipes](#recipes)
- [Gotchas](#gotchas)

```python
>>> import listorm
>>> users = [
...     {'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'},
...     {'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'},
...     {'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': 'Oslo'},
... ]
```

## Instead of a loop

If you are about to write the left column, write the right column.

| Hand-written | listorm |
|---|---|
| `[r for r in rows if r['age'] > 40]` | `where(rows, lambda age: age > 40)` |
| `[{'name': r['name'], 'age': r['age']} for r in rows]` | `select(rows, 'name', 'age')` |
| filter and pick in one comprehension | `select(rows, 'name', where=lambda age: age > 40)` |
| `[r['name'] for r in rows]` | `values(rows, 'name')` |
| `{r['id'] for r in rows}` | `set(values(rows, 'id'))` |
| `{(r['a'], r['b']) for r in rows}` | `set(values(rows, 'a', 'b'))` |
| `{r['id']: r['name'] for r in rows}` | `asdict(rows, 'id', select=['name'])` |
| `for r in rows: r['total'] = r['price'] * r['qty']` | `add_column(rows, total=lambda price, qty: price * qty)` |
| `for r in rows: if r['dept'] == 'dev': r['age'] += 1` | `update(rows, age=lambda age: age + 1, where=lambda dept: dept == 'dev')` |
| `sorted(rows, key=lambda r: (r['dept'], -r['age']))` | `orderby(rows, 'dept', '-age')` |
| a `seen` set and a loop to drop duplicates | `distinct(rows, 'id')` |
| `defaultdict(list)` and a loop to group | `asgroup(rows, 'dept')` |
| a loop that sums or counts per group | `groupby(rows, 'dept', qty=sum, name=len)` |
| `Counter(r['dept'] for r in rows)` | `values_count(rows, 'dept')` |
| a nested loop that matches two lists by id | `join(a, b, on='id', how='left')` |
| a nested comprehension over a list column | `explode(rows, 'tags')` |
| `for i, r in enumerate(rows): r['n'] = i` | `set_enumerate(rows, enum_column_name='n')` |
| a loop collecting the union of keys | `get_allkeys(rows)`, `fillmissed(rows)` |
| comparing two snapshots by hand | `diff(old, new, 'id')`, `merge(old, new, 'id')` |
| `row['k'] = v`, `row.update(k=v)` | `row = addkeys(row, k=v)` |
| `{**a, **b}` | `addkeys(a, **b)` |
| `row.setdefault('k', v)` | `row = asdefault(row, k=v)` |
| `row['k'] = f(row['k'])` | `row = asupdate(row, k=f)` |
| `{k: row[k] for k in keys}` | `asselect(row, keys)` |
| `{k: v for k, v in row.items() if k not in skip}` | `asselect(row, excludes=skip)` |
| `(row['a'], row['b'])` | `asvalues(row, 'a', 'b', exact=True)` |
| `{k: v.strip() for k, v in row.items()}` | `asmap(row, keymap=dict.fromkeys(row, str.strip))` |
| `row['new'] = row.pop('old')` | `row = asrename(row, old='new')` |
| `csv.DictReader` / `csv.DictWriter` boilerplate | `read_csv(path)`, `write_csv(rows, path)` |
| `openpyxl` cell loops | `read_excel(path)`, `write_excel(rows, path)`, `insert_excel(rows, path, uniques='id')` |

Every function returns a new object. Write `rows = add_column(rows, ...)`, not `add_column(rows, ...)` alone.

## Recipes

### Build one row step by step

A parser usually produces one dict at a time: picked values, plus computed values, cleaned, in a fixed column order. Use the row functions in this order: `asdefault` (every column exists), `addkeys` (computed and constant columns), `asupdate` (clean existing values), `asselect` (final columns and order).

```python
>>> COLUMNS = ['id', 'title', 'price', 'currency', 'tags', 'url', 'fetched']
>>> EMPTY = listorm.addkeys(dict.fromkeys(COLUMNS), tags=[])
>>> def clean(value):
...     return value.strip() if isinstance(value, str) else value
>>> def to_int(value):
...     return int(value.replace(',', '')) if value else None
>>> def build_row(picked, fetched):
...     row = listorm.asdefault(picked, defaultmap=EMPTY)
...     row = listorm.addkeys(row, url=lambda id: f'https://example.com/items/{id}', fetched=fetched)
...     row = listorm.asupdate(row, title=clean, price=to_int)
...     return listorm.asselect(row, COLUMNS)
>>> build_row({'title': ' Desk lamp ', 'id': 7, 'price': '1,200', 'junk': 'x'}, '2026-01-02')
{'id': 7, 'title': 'Desk lamp', 'price': 1200, 'currency': None, 'tags': [], 'url': 'https://example.com/items/7', 'fetched': '2026-01-02'}
```

Why it is written this way:

- `clean` and `to_int` name their parameter `value`. It is not a column name, so they receive the value of the column being updated.
- `url=lambda id: ...` names a column, so it receives that column.
- `asdefault` comes first, so later callbacks can rely on every column being present.
- `asselect(row, COLUMNS)` drops `junk` and fixes the order. Add `strict=True` to fail on a misspelled column name.

For many rows at once, the same steps are `map(asdefault)`, `add_column`, `update`, `select`.

### Keep only the rows not seen before

```python
>>> saved = [{'id': 1, 'title': 'a'}, {'id': 2, 'title': 'b'}]
>>> fetched = [{'id': 2, 'title': 'b'}, {'id': 3, 'title': 'c'}]
>>> known = set(listorm.values(saved, 'id'))
>>> listorm.where(fetched, lambda id: id not in known)
[{'id': 3, 'title': 'c'}]
```

With a key of two columns, `values` gives tuples, and the `where` callback takes both columns:

```python
>>> saved = [{'shop': 'x', 'id': 1}, {'shop': 'y', 'id': 1}]
>>> fetched = [{'shop': 'x', 'id': 1, 'title': 'a'}, {'shop': 'x', 'id': 2, 'title': 'b'}]
>>> known = set(listorm.values(saved, 'shop', 'id'))
>>> listorm.select(fetched, 'shop', 'id', 'title', where=lambda shop, id: (shop, id) not in known)
[{'shop': 'x', 'id': 2, 'title': 'b'}]
```

### Filter rows that have different keys

When one list holds several kinds of rows, a `where` parameter may be missing from some rows. Give it a default.

```python
>>> events = [{'kind': 'order', 'order_no': 'o1'}, {'kind': 'refund', 'refund_no': 'f1'}, {'note': 'x'}]
>>> listorm.select(events, 'order_no', where=lambda kind=None: kind == 'order')
[{'order_no': 'o1'}]
```

### Take a nested value out of each row

```python
>>> cells = [{'kind': 'data', 'body': {'id': 1}}, {'kind': 'banner', 'body': None}, {'kind': 'data', 'body': {'id': 2}}]
>>> listorm.values(listorm.where(cells, lambda kind: kind == 'data'), 'body')
[{'id': 1}, {'id': 2}]
```

### Turn a list column into rows

```python
>>> posts = [
...     {'post_id': 'p1', 'text': 'hello', 'files': [{'kind': 'image', 'url': 'u1'}, {'kind': 'pdf', 'url': 'u2'}]},
...     {'post_id': 'p2', 'text': 'bye', 'files': []},
... ]
>>> files = listorm.explode(listorm.select(posts, 'post_id', 'files'), 'files', index='n', unpack=True)
>>> for f in files: print(f)
{'post_id': 'p1', 'kind': 'image', 'url': 'u1', 'n': 1}
{'post_id': 'p1', 'kind': 'pdf', 'url': 'u2', 'n': 2}
```

### Number repeated rows

Two rows with the same content cannot be told apart. Number them inside their group and build an id from the content plus the number.

```python
>>> lines = [{'day': 'mon', 'item': 'pen'}, {'day': 'mon', 'item': 'pen'}, {'day': 'tue', 'item': 'ink'}]
>>> numbered = listorm.set_enumerate(lines, 'day', 'item', enum_column_name='seq')
>>> for r in listorm.add_column(numbered, row_id=lambda day, item, seq: f'{day}-{item}-{seq}'): print(r)
{'day': 'mon', 'item': 'pen', 'seq': 0, 'row_id': 'mon-pen-0'}
{'day': 'mon', 'item': 'pen', 'seq': 1, 'row_id': 'mon-pen-1'}
{'day': 'tue', 'item': 'ink', 'seq': 0, 'row_id': 'tue-ink-0'}
```

### Sum or count with a condition

```python
>>> orders = [{'item': 'desk', 'qty': 1}, {'item': 'lamp', 'qty': 2}, {'item': 'lamp', 'qty': 1}]
>>> sum(listorm.values(listorm.where(orders, lambda item: item == 'lamp'), 'qty'))
3
>>> listorm.groupby(orders, 'item', qty=sum)
[{'item': 'desk', 'qty': 1}, {'item': 'lamp', 'qty': 3}]
```

### Translate codes with a lookup table

A dict in `update` is a lookup table. Build it from records with `asdict`.

```python
>>> depts = [{'code': 'dev', 'label': 'Development'}, {'code': 'ops', 'label': 'Operations'}]
>>> labels = listorm.asdict(depts, 'code', select=['label'])
>>> labels
{'dev': 'Development', 'ops': 'Operations'}
>>> listorm.values(listorm.update(users, dept=labels), 'name', 'dept')
[('Ann', 'Development'), ('Bob', 'Operations'), ('Cid', 'Development')]
```

### Group by a computed value

`groupby` takes column names only. Add the computed column first.

```python
>>> by_initial = listorm.add_column(users, initial=lambda city: city[0])
>>> listorm.groupby(by_initial, 'initial', name=list, age=max)
[{'initial': 'O', 'name': ['Ann', 'Cid'], 'age': 31}, {'initial': 'L', 'name': ['Bob'], 'age': 45}]
```

### Collapse several partial dicts into one

Group by a constant column, with one aggregate function per column.

```python
>>> parts = [{'title': 'Lamp', 'price': None}, {'price': 12, 'maker': 'Acme'}, {'title': 'Lamp (new)'}]
>>> def first_value(values):
...     return next((v for v in values if v not in (None, (), '')), None)
>>> aggset = dict.fromkeys(listorm.get_allkeys(parts), first_value)
>>> merged = listorm.groupby(listorm.add_column(parts, _all=0), '_all', aggset=aggset)
>>> listorm.drop(merged, '_all')
[{'title': 'Lamp', 'price': 12, 'maker': 'Acme'}]
```

Rows that lack a column contribute `()` to the list, which `first_value` skips. An empty input gives `[]`, so take the single row with `next(iter(result), {})`.

### Lay new columns over some rows

A left join keeps every row of the left list and adds the columns of the matching right rows.

```python
>>> saved = [{'id': 1, 'title': 'a'}, {'id': 2, 'title': 'b'}, {'id': 3, 'title': 'c'}]
>>> patches = [{'id': 2, 'images': ['x.png']}]
>>> rows = listorm.join(saved, patches, on='id', how='left')
>>> for r in listorm.select(listorm.fillmissed(rows), 'id', 'title', 'images'): print(r)
{'id': 1, 'title': 'a', 'images': None}
{'id': 2, 'title': 'b', 'images': ['x.png']}
{'id': 3, 'title': 'c', 'images': None}
```

### Clean every value of a dict

```python
>>> form = {'user': ' ann ', 'city': ' Oslo', 'newsletter': 'on'}
>>> listorm.asmap(listorm.asselect(form, excludes=['newsletter']), keymap=dict.fromkeys(form, str.strip))
{'user': 'ann', 'city': 'Oslo'}
```

### Pick the best item

```python
>>> quotes = [{'vendor': 'a', 'score': 3}, {'vendor': None, 'score': 9}, {'vendor': 'c', 'score': 7}]
>>> listorm.orderby(listorm.where(quotes, lambda vendor: vendor), '-score')[0]
{'vendor': 'c', 'score': 7}
```

### Report what changed since the last run

```python
>>> old = [{'id': 1, 'price': 10}, {'id': 2, 'price': 20}]
>>> new = [{'id': 2, 'price': 25}, {'id': 3, 'price': 30}]
>>> changes = listorm.diff(old, new, 'id')
>>> [a.pk for a in changes.added], [d.pk for d in changes.deleted]
([3], [1])
>>> [(u.pk, u.where, u.before['price'], u.after['price']) for u in changes.updated]
[(2, ['price'], 20, 25)]
>>> listorm.merge(old, new, 'id')
[{'id': 1, 'price': 10}, {'id': 2, 'price': 25}, {'id': 3, 'price': 30}]
```

### Append only new rows to a JSON Lines file

listorm reads JSON Lines; writing goes through the `jsonlines` package.

```python
import os
import jsonlines
import listorm

def append_new(path, rows, key):
    saved = listorm.read_jsonline(path) if os.path.exists(path) else []
    known = set(listorm.values(saved, key))
    new = listorm.distinct(listorm.where(rows, lambda **row: row[key] not in known), key)
    with jsonlines.open(path, mode='a') as writer:
        writer.write_all(new)
    return new
```

```python
>>> append_new('items.jsonl', [{'id': 1, 'tags': ['a']}, {'id': 2, 'tags': []}], 'id')
[{'id': 1, 'tags': ['a']}, {'id': 2, 'tags': []}]
>>> append_new('items.jsonl', [{'id': 2, 'tags': []}, {'id': 3, 'tags': ['b']}], 'id')
[{'id': 3, 'tags': ['b']}]
>>> listorm.values(listorm.read_jsonline('items.jsonl'), 'id')
[1, 2, 3]
```

### Export a report: join, sort, pick and rename columns

Keep the output columns and their headers in one dict. Its keys select and order the columns; the dict itself renames them.

```python
>>> staff = [{'name': 'Ann', 'dept_code': 'dev', 'age': 31}, {'name': 'Bob', 'dept_code': 'ops', 'age': 45}, {'name': 'Cid', 'dept_code': 'hr', 'age': 27}]
>>> teams = [{'dept_code': 'dev', 'dept_name': 'Development'}, {'dept_code': 'ops', 'dept_name': 'Operations'}]
>>> HEADERS = {'dept_name': 'Team', 'name': 'Name', 'age': 'Age'}
>>> report = listorm.join(staff, teams, on='dept_code', how='left')
>>> report = listorm.orderby(report, '-age')
>>> report = listorm.select(listorm.fillmissed(report, ''), list(HEADERS))
>>> report = listorm.rename(report, renamemap=HEADERS)
>>> for r in report: print(r)
{'Team': 'Operations', 'Name': 'Bob', 'Age': 45}
{'Team': 'Development', 'Name': 'Ann', 'Age': 31}
{'Team': '', 'Name': 'Cid', 'Age': 27}
>>> listorm.write_excel(report, 'report.xlsx')
'report.xlsx'
```

### Keep adding to one Excel file

```python
>>> listorm.insert_excel([{'id': 1, 'title': 'a'}, {'id': 2, 'title': 'b'}], 'items.xlsx', uniques='id')
2
>>> listorm.insert_excel([{'id': 2, 'title': 'b'}, {'id': 3, 'title': 'c'}], 'items.xlsx', uniques='id')
1
>>> listorm.read_excel('items.xlsx').values('id')
[1, 2, 3]
```

### Read a CSV file into typed rows

```python
>>> listorm.write_csv([{'sku': 'A1', 'qty': 3, 'price': 1.5}], 'stock.csv')
>>> listorm.read_csv('stock.csv').set_number_type(qty=0, price=0.0)
[{'sku': 'A1', 'qty': 3, 'price': 1.5}]
```

## Gotchas

Each item links to the place where it is shown with an example.

**Results and copies**

1. Nothing is changed in place. A call whose result you do not keep does nothing. [Details](conventions.md#nothing-is-changed-in-place)
2. `select` copies rows even with only `where=`. `where()`, `distinct`, `orderby`, `asgroup` and `Listorm.filter` return the original dicts. [Details](conventions.md#nothing-is-changed-in-place)
3. Copies are shallow. A default list from `asdefault` / `addkeys` is the same list object in every row.

**Callbacks**

4. A callback gets the columns named by its parameters, not the row. Use `lambda **row:` for the whole row. [Details](conventions.md#callbacks-receive-columns-by-parameter-name)
5. A cleaner function whose parameter is named like some column (`name`, `title`, `id`) receives that column instead of the value being updated. Name the parameter `value`. [Details](conventions.md#value-callbacks)
6. In `addkeys` / `add_column`, a callback whose parameters match no column raises `KeyError` for the new key. So `addkeys(row, shout=str.upper)` fails; `asupdate(row, name=str.upper)` works. [Details](conventions.md#value-callbacks)
7. A parameter default is honoured in `where` callbacks, but in value callbacks only when another parameter matches a column. [Details](conventions.md#value-callbacks)
8. A `where` parameter that some rows lack raises `TypeError`. Give it a default. [Details](conventions.md#where-callbacks)
9. A `TypeError` raised inside a callback can surface as a different error, because listorm retries the call with other arguments. Test the callback on one row directly.
10. `asmap` is the only function with positional callbacks: `(value)` or `(value, row)`. [Details](row.md#asmap)

**Maps**

11. `asupdate` / `update` never create a key and ignore unknown names silently. Use `addkeys` / `add_column`. [Details](row.md#asupdate)
12. `asupdate` / `update` ignore falsy constants (`0`, `''`, `None`, `[]`). [Details](conventions.md#constants-dicts-and-falsy-values-in-a-map)
13. A `dict` given as a map value is a lookup table, not a value. To store a dict, put it in the first argument of `addkeys`. [Details](conventions.md#constants-dicts-and-falsy-values-in-a-map)
14. Column names equal to parameter names (`item`, `records`, `where`, `keymap`, `renames`, ...) or that are not identifiers must go through the packed dict (`keymap={...}`), by keyword. [Details](conventions.md#packed-and-unpacked-arguments)
15. Options after a column list must be keywords. `asdict(rows, 'id', ['name'])` and `set_enumerate(rows, 'day', 'seq')` treat the last argument as another column. [Details](conventions.md#packed-and-unpacked-arguments)

**Missing keys**

16. `select`, `asselect`, `values`, `asvalues` skip missing keys silently; they do not fill `None`. Use `strict=True` (New in 1.3.7), `exact=True`, or normalize first with `fillmissed` / `asdefault`. [Details](conventions.md#missing-keys)
17. `values(rows, 'k')` gives `()` for a row without `k`. The same `()` is what a `groupby` aggregate receives for it. [Details](records.md#values)
18. `orderby` raises on a missing column, and on `None` mixed with other values. [Details](records.md#orderby)

**Grouping and joining**

19. `groupby` keys must be column names. A function raises `TypeError` (New in 1.3.7; it silently made one group before). [Details](records.md#groupby)
20. `groupby(rows, [])` groups by the whole row, not "everything in one group". Use `aggregate(rows, col=fn)` for that (1.3.9). [Details](records.md#groupby)
21. `set_enumerate` counts from 0. [Details](records.md#set_enumerate)
22. `asdict` keeps the last row for a repeated key, without a warning. [Details](records.md#asdict)
23. The `join` function does not pad unmatched rows; `Listorm.join` does. When both sides share a non-key column, the right side wins. [Details](records.md#join)
24. `merge()` appends new rows at the end by default; `Listorm.merge()` puts them at the front. [Details](records.md#merge)
25. `guess_type` is broken and always raises. [Details](records.md#guess_type)

**Listorm class**

26. `count`, `first`, `last`, `exists` are properties. `ls.count()` raises `TypeError`. [Details](listorm-class.md#count)
27. `Listorm.join` has no `on=`; use `left_on=`. With different `uniques` on both sides it can return nothing. [Details](listorm-class.md#join)
28. `max` / `min` skip falsy values, so `0` is never the minimum. [Details](listorm-class.md#max)
29. Most methods drop `uniques`; slices and `+` re-fill missing keys. [Details](listorm-class.md#which-methods-keep-uniques-and-fill_value)
30. `Listorm.explode` on an object with `uniques` usually raises `UniqueConstraintError`. [Details](listorm-class.md#explode)

**Files**

31. `listorm.read_csv` and `listorm.read_excel` return a `Listorm`; `read_jsonline` returns a plain list. [Details](io.md)
32. `read_csv` returns every value as `str`. `insert_csv` therefore needs string keys, and it always reads the existing file as UTF-8. [Details](io.md#insert_csv)
33. `read_excel` returns an empty result for a path that does not exist, and rows may lack trailing empty columns. [Details](io.md#read_excel)
34. `write_excel(mode='overwrite')` and `insert_excel` replace the whole workbook; other sheets are lost. `write_excel` with empty records writes nothing. [Details](io.md#write_excel)
35. There is no JSON Lines writer. [Details](io.md#writing-json-lines)
