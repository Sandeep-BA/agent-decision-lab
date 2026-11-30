"""Gaps and islands in SQLite: four island methods, a tolerance, local days and missing invoice numbers.
Author: Sandeep Belgavi. Synthetic data only."""
import json
import model
import sql


def sql_matches_model(p):
    rows = [(q, ts, model.day_of(ts, p['offset_min'])) for q, ts in model.events(p)]
    got = [(x['group'], x['start'], x['end'], x['active_days'], x['rows'])
           for x in model.islands_from(model.assign(rows, p['method'], p['tolerance'], p['partition']))]
    return got == [tuple(r) for r in sql.islands(rows, p['method'], p['tolerance'], p['partition'])]


def main():
    out = {'sqlite_window_functions': 'available',
           'presets': {}, 'sql_equals_model_on_every_preset': all(sql_matches_model(dict(v)) for v in model.PRESETS.values()),
           'missing_invoice_numbers': sql.missing_numbers([1001, 1002, 1003, 1006, 1007, 1010, 1011, 1012])}
    for name in ('one_row_per_day', 'duplicates_row_number', 'duplicates_dense_rank', 'tolerance_one_day', 'local_day_offset',
                 'two_queues_not_partitioned'):
        m = model.run_preset(name)['metrics']
        out['presets'][name] = {k: m[k] for k in ('rows', 'duplicate_day_rows', 'islands_found', 'reference_islands',
                                                  'longest_run_days', 'reference_longest_run_days', 'correct',
                                                  'rows_on_another_day_than_utc', 'reference_islands_by_utc_day')}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
