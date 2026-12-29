let
    Raw = Csv.Document(File.Contents(DataFolder & "\products.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"product_id", Int64.Type}, {"product_name", type text}, {"category", type text}, {"unit_cost", type number}, {"unit_price", type number}, {"lead_time_days", Int64.Type}, {"order_cost", type number}, {"holding_rate", type number}}, "en-US")
in
    Typed
