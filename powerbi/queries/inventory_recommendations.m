let
    Raw = Csv.Document(File.Contents(DataFolder & "\inventory_recommendations.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"product_id", Int64.Type}, {"product_name", type text}, {"category", type text}, {"service_level", type number}, {"avg_daily_forecast", type number}, {"sigma_daily", type number}, {"lead_time_days", Int64.Type}, {"safety_stock", type number}, {"reorder_point", type number}, {"eoq", type number}, {"on_hand", Int64.Type}, {"on_order", Int64.Type}, {"inventory_position", type number}, {"days_of_cover", type number}, {"stockout_prob_lead_time", type number}, {"status", type text}, {"suggested_order_qty", type number}, {"excess_value", type number}}, "en-US")
in
    Typed
