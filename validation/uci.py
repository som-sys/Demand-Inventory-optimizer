"""Rebuild the aggregate demand panel with python validation/uci.py archive.zip."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'src'))
import forecast as F


def prepare(path):
    if sha256(path.read_bytes()).hexdigest() != 'f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b':
        raise ValueError('Expected the original UCI Online Retail ZIP, see validation/README.md')
    with ZipFile(path) as z, z.open('Online Retail.xlsx') as f:
        rows = pd.read_excel(f, engine='openpyxl', dtype={'StockCode': str, 'InvoiceNo': str},
                             usecols=['InvoiceNo','StockCode','Quantity','InvoiceDate','UnitPrice','Country'])
    rows = rows[(rows.Country == 'United Kingdom') & (rows.Quantity > 0) &
                (rows.UnitPrice > 0) & ~rows.InvoiceNo.str.startswith('C') &
                rows.StockCode.str.fullmatch('[0-9]{5}[A-Za-z]*', na=False)].copy()
    rows['day'] = rows.InvoiceDate.dt.normalize()
    days = pd.date_range('2010-12-01', '2011-12-08')
    # Pick the cohort before the first validation day. Exclude the partial last day.
    counts = rows[rows.day < days[-112]].groupby('StockCode').day.nunique()
    codes = counts.sort_values(ascending=False, kind='stable').head(20).index
    panel = rows.groupby(['day','StockCode']).Quantity.sum().unstack()
    panel.reindex(index=days,columns=codes).fillna(0).astype(int).to_csv(
        ROOT/'daily.csv',index_label='date',lineterminator='\n')


def validate():
    panel = pd.read_csv(ROOT/'daily.csv',parse_dates=['date'])
    sales = panel.melt('date',var_name='sku',value_name='units_sold')
    sales['product_id'] = pd.factorize(sales.sku)[0]+1
    sales['promo_flag'] = sales['holiday_flag'] = 0
    products = pd.DataFrame({'product_id': sales.product_id.unique(),'category':'Retail'})
    features = F.make_features(sales, products)
    bt = F.run_backtest(features,products)
    winner, scores = F.select_model(bt)
    test = bt[bt.fold > 0]
    results = F.summarize(test)[0].merge(scores[['model','WAPE']].rename(
        columns={'WAPE':'selection_WAPE'}),on='model')
    results['selected'] = results.model == winner
    chosen = test.loc[test.model == winner].copy()
    chosen["absolute_error"] = (chosen.forecast - chosen.actual).abs()
    errors = chosen.groupby("product_id").absolute_error.sum()
    errors.index = panel.columns[1:][errors.index - 1]
    print("Largest shares of absolute error (%)")
    print((100 * errors / errors.sum()).nlargest(3).round(2))
    print(results)
    return results


if __name__ == '__main__':
    if len(sys.argv) > 1:
        prepare(Path(sys.argv[1]))
    validate().to_csv(ROOT/'metrics.csv',index=False,float_format='%.6f',lineterminator='\n')
