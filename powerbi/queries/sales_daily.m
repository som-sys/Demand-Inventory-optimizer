let
    Raw = Csv.Document(File.Contents(DataFolder & "\sales_daily.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"date", type datetime}, {"product_id", Int64.Type}, {"units_sold", type number}, {"price", type number}, {"promo_flag", Int64.Type}, {"holiday_flag", Int64.Type}, {"product_name", type text}, {"category", type text}}, "en-US")
in
    Typed
