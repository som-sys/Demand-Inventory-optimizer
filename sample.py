"""Generate synthetic daily records with weekly seasonality and mild growth."""
from pathlib import Path
import random
import pandas as pd

rng = random.Random(42)
folder = Path('example')
folder.mkdir(exist_ok=True)
products, sales, stock = [], [], []
for i, name in enumerate(['Tea', 'Coffee', 'Cocoa', 'Chai']):
    key = i+1
    price = 90 + 20*i
    products.append([key, name, 'Drinks', price*.6, price, 4+i, 180, .22])
    stock.append([key, 90+i*40, 0])
    for day, date in enumerate(pd.date_range('2025-01-01', periods=280)):
        promo = int(day%23 == 0)
        qty = 10+i*5+day//35+8*(date.weekday()>4)+5*promo+rng.randint(-4,4)
        sales.append([date.date(),key,qty,price,promo,0])

for table, rows in zip(['products','sales_daily','inventory_snapshot'],[products,sales,stock]):
    headers = pd.read_csv(f'templates/{table}.csv').columns
    pd.DataFrame(rows,columns=headers).to_csv(folder/f'{table}.csv',index=False)

