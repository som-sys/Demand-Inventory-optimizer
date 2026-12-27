import pandas as pd

sales = pd.read_csv('example/sales_daily.csv',parse_dates=['date'])
test = pd.read_csv('outputs/backtest_predictions.csv', parse_dates=['date'])
lag = sales.assign(date=sales.date + pd.Timedelta(days=28))
pairs = test.merge(lag, on=['date','product_id'],validate='many_to_one')
assert len(pairs)==len(test)
for name in ['units_sold','forecast']:
    print(name, 100*(pairs.actual-pairs[name]).abs().sum()/pairs.actual.sum())
