# Retail inventory planning

How early should a shop reorder? I used daily sales to compare the cost of carrying extra stock with the cost of running out.

On the [sample data](example), the 95% policy cut simulated costs by 17.7% without any stockout days. That's a result for four fictional products, so I'd check it against actual supplier lead times before using it in a shop.

[Open the upload tool](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [View the comparison](results.png)

Upload the three example CSVs together or drop in your own CSV, Excel or ZIP files. The dashboard opens automatically with daily forecasts, model comparisons, reorder suggestions and cost simulations. Filter by product or category and adjust the inventory service target without leaving the page.

The example above used weekly averages only. The dashboard compares available models and selects the lowest backtest error, so results can differ. Excel, CSV and the [Power BI report](powerbi/Retail.pbip) are optional. [Desktop setup](powerbi/POWERBI_GUIDE.md).

## Run locally

    python -m pip install -r requirements.txt
    python -m streamlit run app/streamlit_app.py

[More about the data, methods and limitations](GUIDE.md)
