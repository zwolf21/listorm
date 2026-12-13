# File I/O: CSV, Excel, JSON Lines

> Documented against listorm commit `071a71b` (released as 1.3.7). Examples were run with Python 3.14.10.

[Home](index.md) | [Conventions](conventions.md) | [Row functions](row.md) | [Records functions](records.md) | [Listorm class](listorm-class.md) | **File I/O** | [Recipes and gotchas](recipes.md)

| Function | Does | Returns |
|---|---|---|
| [`read_csv`](#read_csv) | read a CSV file | `Listorm`, every value a `str` |
| [`write_csv`](#write_csv) | write records as CSV | CSV text, or `None` when writing to a file |
| [`insert_csv`](#insert_csv) | merge records into an existing CSV file by key | `None` |
| [`read_excel`](#read_excel) | read one sheet of an `.xlsx` file | `Listorm`, typed values |
| [`write_excel`](#write_excel) | write records to an `.xlsx` file | file name, or `bytes` when no file is given |
| [`insert_excel`](#insert_excel) | merge records into an existing `.xlsx` sheet by key | number of rows changed |
| [`read_jsonline`](#read_jsonline) | read a JSON Lines file | plain `list` |

There is no JSON Lines writer in listorm; see [Writing JSON Lines](#writing-json-lines).

`Listorm` objects also have [`to_csv`](listorm-class.md#to_csv), [`to_excel`](listorm-class.md#to_excel) and [`Listorm.from_csv`](listorm-class.md#from_csv).

Excel support uses `openpyxl`, images use `Pillow`, JSON Lines uses `jsonlines`. All three are installed with listorm.

The examples use relative file names and this data:

```python
>>> import listorm
>>> users = [
...     {'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'},
...     {'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'},
...     {'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': None},
... ]
```

## CSV

### `write_csv`

```text
write_csv(records, filename=None, fields=None, encoding='utf-8', lineterminator='\n', **csv_kwargs)
```

| Parameter | Meaning |
|---|---|
| `filename` | file to write. `None` returns the CSV text instead |
| `fields` | header columns, in order. Default: every key that appears in any row ([`get_allkeys`](records.md#get_allkeys)) |
| `encoding` | file encoding |
| `lineterminator` | line ending, default `'\n'` |
| `csv_kwargs` | passed to `csv.DictWriter` (`delimiter`, `quoting`, `extrasaction`, ...) |

```python
>>> print(listorm.write_csv(users), end='')
name,dept,age,city
Ann,dev,31,Oslo
Bob,ops,45,Lima
Cid,dev,27,
>>> listorm.write_csv(users, 'users.csv')
>>> print(open('users.csv', encoding='utf-8').read(), end='')
name,dept,age,city
Ann,dev,31,Oslo
Bob,ops,45,Lima
Cid,dev,27,
```

Notes:

- `None` and missing keys are written as empty cells.
- If `fields` does not list every key of every row, `csv.DictWriter` raises `ValueError`. Pass `extrasaction='ignore'` to write a subset of columns.

  ```python
  >>> listorm.write_csv(users, fields=['name', 'age'])
  Traceback (most recent call last):
      ...
  ValueError: dict contains fields not in fieldnames: ...
  >>> print(listorm.write_csv(users, fields=['name', 'age'], extrasaction='ignore'), end='')
  name,age
  Ann,31
  Bob,45
  Cid,27
  ```

- The folder must exist. `write_csv` does not create directories (`write_excel` does).
- Lists and dicts in a cell are written with `str()`. They do not come back as lists when read.

### `read_csv`

```text
read_csv(file, encoding='utf-8', uniques=None, **csv_reader_kwargs) -> Listorm
```

| Parameter | Meaning |
|---|---|
| `file` | a path as `str`, or an open text file object (`io.StringIO` works). A `pathlib.Path` or a binary file raises `ValueError: Invalid csv file type` |
| `encoding` | used when `file` is a path |
| `uniques` | column(s) that must be unique; see [`Listorm`](listorm-class.md#listorm) |
| `fields` | column names to use when the file has no header row (then the first line is data) |
| `csv_reader_kwargs` | passed to `csv.reader` (`delimiter`, `quotechar`, ...) |

```python
>>> rows = listorm.read_csv('users.csv')
>>> type(rows).__name__
'Listorm'
>>> rows.print()
{'name': 'Ann', 'dept': 'dev', 'age': '31', 'city': 'Oslo'}
{'name': 'Bob', 'dept': 'ops', 'age': '45', 'city': 'Lima'}
{'name': 'Cid', 'dept': 'dev', 'age': '27', 'city': ''}
```

**Every value is a `str`**, and an empty cell is `''`, not `None`. Convert with [`set_number_type`](listorm-class.md#set_number_type) or [`update`](records.md#update):

```python
>>> rows.set_number_type(age=0).first
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'}
```

No header row, another delimiter, a file object:

```python
>>> import io
>>> listorm.read_csv(io.StringIO('1;Ann\n2;Bob\n'), fields=['id', 'name'], delimiter=';')
[{'id': '1', 'name': 'Ann'}, {'id': '2', 'name': 'Bob'}]
```

Notes:

- A line with fewer cells than the header gives a row that lacks the trailing keys (the result is built with `fill_missed=False`).

  ```python
  >>> listorm.read_csv(io.StringIO('a,b\n1,2\n3\n')).data
  [{'a': '1', 'b': '2'}, {'a': '3'}]
  ```

- For a file with a byte order mark (as saved by Excel), pass `encoding='utf-8-sig'`. With plain `'utf-8'` the first column name starts with `'\ufeff'`.
- `listorm.api.read_csv(file, encoding='utf-8', fields=None, **csv_kwargs)` is the same reader returning a plain `list`.

### `insert_csv`

```text
insert_csv(records, csv, uniques, mode='create', append=False, fields=None, encoding='utf-8', lineterminator='\n', **csv_reader_kwargs)
```

Merges `records` into the CSV file `csv` and rewrites the file. It is [`merge`](records.md#merge) with the file content as the base.

| Parameter | Meaning |
|---|---|
| `csv` | path of the CSV file |
| `uniques` | key column(s) that identify a row |
| `mode` | `'create'` (default): add rows whose key is not in the file. `'update'`: overwrite rows whose key is in the file. `'delete'`: remove file rows whose key is not in `records`. A tuple combines them |
| `append` | `False` (default): new rows go to the **top** of the file. `True`: to the bottom |
| `fields`, `encoding`, `lineterminator` | as in `write_csv`, for the rewritten file |

```python
>>> stock = [{'sku': 'A1', 'qty': '3'}, {'sku': 'B2', 'qty': '5'}]
>>> listorm.insert_csv(stock, 'stock.csv', uniques='sku')            # file does not exist: created
>>> listorm.insert_csv([{'sku': 'B2', 'qty': '9'}, {'sku': 'C3', 'qty': '1'}], 'stock.csv', uniques='sku', append=True)
>>> print(open('stock.csv').read(), end='')
sku,qty
A1,3
B2,5
C3,1
>>> listorm.insert_csv([{'sku': 'B2', 'qty': '9'}], 'stock.csv', uniques='sku', mode='update')
>>> print(open('stock.csv').read(), end='')
sku,qty
A1,3
B2,9
C3,1
```

Notes:

- **Key values must be strings.** Rows read back from the file hold strings, and `1 != '1'`, so a numeric key never matches and the row is added again on every call.

  ```python
  >>> listorm.insert_csv([{'id': 1, 'v': 'a'}], 'ids.csv', uniques='id')
  >>> listorm.insert_csv([{'id': 1, 'v': 'a'}], 'ids.csv', uniques='id')
  >>> print(open('ids.csv').read(), end='')
  id,v
  1,a
  1,a
  ```

- The existing file is always read as UTF-8; `encoding` only applies to writing. With another encoding the second call fails to read the file. Use `insert_csv` with UTF-8 files only.
- When the file does not exist and `mode` does not include `'create'`, `FileNotFoundError` is raised.
- The whole file is read and rewritten on every call.

## Excel

### `write_excel`

```text
write_excel(records, file=None, sheet_name=None, mode='overwrite', image_fields=None)
```

| Parameter | Meaning |
|---|---|
| `records` | list of dicts (a single dict is accepted as one row) |
| `file` | path of the `.xlsx` file. `None` returns the file content as `bytes` |
| `sheet_name` | sheet to write. Default `'Sheet1'` in a new workbook |
| `mode` | `'overwrite'` (default) or `'append'` |
| `image_fields` | list of `(column, height, width)`; see below |

Returns `file`, or `bytes` when `file` is `None`.

```python
>>> listorm.write_excel(users, 'users.xlsx')
'users.xlsx'
>>> type(listorm.write_excel(users)).__name__
'bytes'
>>> listorm.write_excel(users, 'out/2026/users.xlsx')      # missing folders are created
'out/2026/users.xlsx'
```

The header row is the keys of the first row, followed by keys that only later rows have. Missing values are written as empty cells.

**`mode='overwrite'` replaces the whole file, not only the sheet.** Every other sheet in an existing workbook is lost. `mode='append'` opens the existing file, keeps its other sheets, and adds the rows below the existing rows of `sheet_name` (the sheet is created if needed).

```python
>>> import openpyxl
>>> listorm.write_excel(users, 'book.xlsx', sheet_name='people')
'book.xlsx'
>>> listorm.write_excel(users[:1], 'book.xlsx', sheet_name='extra', mode='append')
'book.xlsx'
>>> openpyxl.load_workbook('book.xlsx').sheetnames
['people', 'extra']
>>> listorm.write_excel(users[:1], 'book.xlsx', sheet_name='extra')      # overwrite: 'people' is gone
'book.xlsx'
>>> openpyxl.load_workbook('book.xlsx').sheetnames
['extra']
```

In append mode the columns follow the header already in the sheet. Keys that are not in that header are dropped; keys the new rows lack are left empty.

```python
>>> listorm.write_excel([{'city': 'Rome', 'name': 'Fay', 'badge': 7}], 'users.xlsx', mode='append')
'users.xlsx'
>>> listorm.read_excel('users.xlsx').last
{'name': 'Fay', 'dept': None, 'age': None, 'city': 'Rome'}
```

Notes:

- **An empty `records` writes nothing.** The function returns `b''`, no file is created, and an existing file is left untouched.

  ```python
  >>> import os
  >>> listorm.write_excel([], 'empty.xlsx'), os.path.exists('empty.xlsx')
  (b'', False)
  ```

- A file is saved to a temporary file first and then swapped in, so a failed save does not damage the existing file.
- A cell cannot hold a `list` or a `dict`; such a value raises `ValueError`. Convert it to text first (for example with `update` and `json.dumps`), or save as JSON Lines.
- Any other `mode` raises `ValueError`.

**Images.** `image_fields=[(column, height, width)]` puts images into cells. The values of that column must be image file content as `bytes` (PNG, JPEG, ...). Height and width are in pixels. The cell value itself is left empty, so the column reads back as empty.

```python
>>> from PIL import Image
>>> buffer = io.BytesIO()
>>> Image.new('RGB', (40, 30), 'red').save(buffer, 'PNG')
>>> badges = [{'name': 'Ann', 'photo': buffer.getvalue()}, {'name': 'Bob', 'photo': buffer.getvalue()}]
>>> listorm.write_excel(badges, 'badges.xlsx', image_fields=[('photo', 60, 80)])
'badges.xlsx'
>>> len(openpyxl.load_workbook('badges.xlsx').active._images)
2
```

### `read_excel`

```text
read_excel(file=None, fields_contains=None, uniques=None, sheet_name=None, start_rows=0, start_cols=0, prettify_column_names=True) -> Listorm
```

| Parameter | Meaning |
|---|---|
| `file` | path, open binary file, `io.BytesIO`, or an `openpyxl` workbook |
| `sheet_name` | sheet to read. Default: the only sheet, or the active sheet when there are several |
| `fields_contains` | some of the header names; the table is searched for in the sheet (see below) |
| `start_rows`, `start_cols` | 0-based position of the header row and first column, when the table does not start at `A1` |
| `uniques` | column(s) that must be unique; see [`Listorm`](listorm-class.md#listorm) |
| `prettify_column_names` | `True` (default): strip spaces and remove line breaks from header names |

The first row of the table is the header. Cell values keep their Excel types (`int`, `float`, `str`, `datetime`, `None`).

```python
>>> listorm.write_excel(users, 'team.xlsx')
'team.xlsx'
>>> team = listorm.read_excel('team.xlsx')
>>> type(team).__name__
'Listorm'
>>> team.print()
{'name': 'Ann', 'dept': 'dev', 'age': 31, 'city': 'Oslo'}
{'name': 'Bob', 'dept': 'ops', 'age': 45, 'city': 'Lima'}
{'name': 'Cid', 'dept': 'dev', 'age': 27}
```

**Rows can lack keys.** In the output above, `Cid` has no `city`: trailing empty cells of a row may be missing from the result, and a completely empty row comes back as `{}`. The result is built with `fill_missed=False`. Wrap it in `Listorm(...)` (or call [`fillmissed`](records.md#fillmissed)) to give every row every column:

```python
>>> listorm.Listorm(listorm.read_excel('team.xlsx')).last
{'name': 'Cid', 'dept': 'dev', 'age': 27, 'city': None}
```

A table that does not start at `A1`: give part of the header in `fields_contains`, or the position in `start_rows` / `start_cols`.

```python
>>> wb = openpyxl.Workbook()
>>> ws = wb.active
>>> ws['A1'] = 'Price list'
>>> ws['C3'], ws['D3'], ws['E3'] = 'code', 'product\nname', 'price'
>>> ws['C4'], ws['D4'], ws['E4'] = 'X1', 'Pen', 1.5
>>> ws['C5'], ws['D5'], ws['E5'] = 'X2', 'Ink', 7
>>> wb.save('report.xlsx')
>>> listorm.read_excel('report.xlsx', fields_contains=['code', 'price'])
[{'code': 'X1', 'productname': 'Pen', 'price': 1.5}, {'code': 'X2', 'productname': 'Ink', 'price': 7}]
>>> listorm.read_excel('report.xlsx', start_rows=2, start_cols=2, prettify_column_names=False)
[{'code': 'X1', 'product\nname': 'Pen', 'price': 1.5}, {'code': 'X2', 'product\nname': 'Ink', 'price': 7}]
```

Notes:

- `fields_contains` finds the first row that contains all the given names, then skips the empty cells on its left. If no row matches, `ValueError` is raised.
- Give **some** of the header names, not all of them. The row must contain the given names plus at least one other cell. Listing every column of a table that starts in column `A` finds nothing:

  ```python
  >>> listorm.read_excel('team.xlsx', fields_contains=['name', 'dept']).count
  3
  >>> listorm.read_excel('team.xlsx', fields_contains=['name', 'dept', 'age', 'city'])
  Traceback (most recent call last):
      ...
  ValueError: Cannot find start row number by ['name', 'dept', 'age', 'city']
  ```

- Reading such a sheet with the defaults fails (`AttributeError`), because the cells of row 1 are taken as header names.
- **A path that does not exist returns an empty `Listorm` without an error.** Check `os.path.exists` yourself if a missing file is a mistake.

  ```python
  >>> listorm.read_excel('no-such-file.xlsx')
  []
  ```

- Raw `bytes` are not accepted. Wrap them: `read_excel(io.BytesIO(content))`.

  ```python
  >>> listorm.read_excel(io.BytesIO(listorm.write_excel(users))).count
  3
  ```

- A `sheet_name` that is not in the workbook raises an `openpyxl` error.
- `listorm.api.read_excel(file, search_fields=None, sheet_name=None, start_rows=0, start_cols=0, ...)` is the same reader returning a plain `list`. Its search parameter is called `search_fields`, not `fields_contains`.

### `insert_excel`

```text
insert_excel(records, file=None, sheet_name=None, uniques=None, mode='create', append=True, ordering=None, selecting=None) -> int
```

Merges `records` into a sheet and rewrites the file. Returns the number of rows created, updated and deleted. This is the usual way to keep adding to one Excel file without duplicates.

| Parameter | Meaning |
|---|---|
| `file` | path of the `.xlsx` file. Created if it does not exist |
| `uniques` | key column(s) that identify a row. `None` compares whole rows |
| `mode` | `'create'` (default), `'update'`, `'delete'`, or a tuple of them; as in [`merge`](records.md#merge) |
| `append` | `True` (default): new rows go to the bottom. `False`: to the top |
| `ordering` | sort keys applied to the merged rows before writing, as in [`orderby`](records.md#orderby) |
| `selecting` | columns to write, in this order |

```python
>>> stock = [{'sku': 'A1', 'qty': 3}, {'sku': 'B2', 'qty': 5}]
>>> listorm.insert_excel(stock, 'stock.xlsx', uniques='sku')
2
>>> listorm.insert_excel([{'sku': 'B2', 'qty': 9}, {'sku': 'C3', 'qty': 1}], 'stock.xlsx', uniques='sku')
1
>>> listorm.read_excel('stock.xlsx')
[{'sku': 'A1', 'qty': 3}, {'sku': 'B2', 'qty': 5}, {'sku': 'C3', 'qty': 1}]
>>> listorm.insert_excel([{'sku': 'B2', 'qty': 9}, {'sku': 'A0', 'qty': 2}], 'stock.xlsx', uniques='sku', mode=('create', 'update'), ordering='sku')
2
>>> listorm.read_excel('stock.xlsx')
[{'sku': 'A0', 'qty': 2}, {'sku': 'A1', 'qty': 3}, {'sku': 'B2', 'qty': 9}, {'sku': 'C3', 'qty': 1}]
>>> listorm.insert_excel([], 'stock.xlsx', uniques='sku')
0
```

Notes:

- Excel keeps number types, so numeric keys work here (unlike `insert_csv`).
- **The file is rewritten in overwrite mode: only the sheet being written survives.** Do not use `insert_excel` on a workbook that has other sheets you need.
- The whole sheet is read and rewritten on every call.
- The key must be unique in the sheet and in `records`, or `UniqueConstraintError` is raised.

## JSON Lines

### `read_jsonline`

```text
read_jsonline(file, mode='r', loads=None) -> list
```

Reads a JSON Lines file (one JSON value per line) into a plain `list`. `loads` is an optional replacement for `json.loads`. Leave `mode` as it is.

```python
>>> with open('rows.jsonl', 'w', encoding='utf-8') as fp:
...     _ = fp.write('{"id": 1, "tags": ["a", "b"]}\n{"id": 2, "tags": []}\n')
>>> listorm.read_jsonline('rows.jsonl')
[{'id': 1, 'tags': ['a', 'b']}, {'id': 2, 'tags': []}]
```

Notes:

- The result is a plain list, not a `Listorm`. Wrap it if you want methods: `Listorm(read_jsonline(path))`.
- A missing file raises `FileNotFoundError`. Guard first when the file may not exist yet:

  ```python
  >>> saved = listorm.read_jsonline('seen.jsonl') if os.path.exists('seen.jsonl') else []
  >>> saved
  []
  ```

- A blank line in the file raises `jsonlines.InvalidLineError`.

### Writing JSON Lines

listorm has no writer. Use the `jsonlines` package, which is installed with listorm. Mode `'a'` appends.

```python
import jsonlines

with jsonlines.open('rows.jsonl', mode='a') as writer:
    writer.write_all([{'id': 3, 'tags': ['c']}])
```

```python
>>> listorm.values(listorm.read_jsonline('rows.jsonl'), 'id')
[1, 2, 3]
```

JSON Lines keeps lists, nested dicts, numbers and `None` as they are, so it is the format that round-trips records without conversion. CSV turns everything into strings; Excel cannot store lists or dicts in a cell.
