from datetime import datetime, date, timedelta


def calc_today_spend(storage):
    today = date.today()
    records = storage.get_snapshots_for_date(today)
    if len(records) < 2:
        return 0.0
    first_balance = records[0][1]
    last_balance = records[-1][1]
    return round(max(0, first_balance - last_balance), 4)


def calc_daily_spends(storage, days=7):
    today = date.today()
    result = []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        records = storage.get_snapshots_for_date(d)
        if len(records) < 2:
            result.append((d, 0.0))
        else:
            spend = max(0, records[0][1] - records[-1][1])
            result.append((d, round(spend, 4)))
    return result
