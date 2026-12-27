# Retail inventory planning

How early should a shop reorder? I used daily sales to compare the cost of carrying extra stock with the cost of running out.

On the [sample data](example), the 95% policy cut simulated costs by 17.7% without any stockout days. That's a result for four fictional products, so I'd check it against actual supplier lead times before using it in a shop.

[Open the upload tool](https://demand-inventory-optimizer-tzxe4cudinbdcwgwj57dcw.streamlit.app/) · [View the comparison](results.png)

Upload the three CSVs in the example folder together to see an automatic Streamlit preview. No download is required. For deeper analysis use the [Power BI report](powerbi/Retail.pbip). The [setup guide](powerbi/POWERBI_GUIDE.md) explains how to refresh it.

## Run locally

    python -m pip install -r requirements.txt
    python -m streamlit run app/streamlit_app.py

[More about the data, methods and limitations](GUIDE.md)
