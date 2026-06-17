from datetime import datetime, date, timedelta


def _spend_from_records(records):
    """Sum all balance decreases between consecutive snapshots. Top-ups are ignored."""
    if len(records) < 2:
        return 0.0
    total = 0.0
    for i in range(1, len(records)):
        delta = records[i - 1][1] - records[i][1]
        if delta > 0:
            total += delta
    return round(total, 4)


def calc_today_spend(storage):
    today = date.today()
    records = storage.get_snapshots_for_date(today)
    return _spend_from_records(records)


def calc_daily_spends(storage, days=7):
    today = date.today()
    result = []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        records = storage.get_snapshots_for_date(d)
        result.append((d, _spend_from_records(records)))
    return result
