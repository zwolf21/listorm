from listorm.api.records import aggregate, asgroup, groupby


rows = [{'dept': 'dev', 'age': 45, 'name': 'Ann'}, {'dept': 'ops', 'age': 30, 'name': 'Bob'}, {'dept': 'dev', 'age': 20, 'name': 'Cid'}]


def test_whole_list_is_one_group():
    # a plain list is one group; only aggregated columns come back (no first-row leftovers)
    assert aggregate(rows, age=sum, name=len) == [{'age': 95, 'name': 3}]
    assert aggregate(rows, aggset={'age': max}, aliases={'age': 'oldest'}) == [{'oldest': 45}]


def test_empty_list_gives_empty_values():
    assert aggregate([], age=sum, name=len) == [{'age': 0, 'name': 0}]
    assert aggregate({}, ['dept'], age=sum) == []


def test_grouped_input_and_positional_form_unchanged():
    assert aggregate(asgroup(rows, 'dept'), ['dept'], {'age': max}, {'age': 'oldest'}) == \
        [{'dept': 'dev', 'oldest': 45}, {'dept': 'ops', 'oldest': 30}]
    assert aggregate(asgroup(rows, 'dept'), ['dept'], {'age': sum}, name=len) == \
        [{'dept': 'dev', 'age': 65, 'name': 2}, {'dept': 'ops', 'age': 30, 'name': 1}]


def test_groupby_with_empty_keys_still_groups_by_whole_row():
    same = [{'a': 1, 'b': 2}, {'a': 1, 'b': 2}, {'a': 1, 'b': 3}]
    assert groupby(same, [], a=len) == [{'a': 2, 'b': 2}, {'a': 1, 'b': 3}]
