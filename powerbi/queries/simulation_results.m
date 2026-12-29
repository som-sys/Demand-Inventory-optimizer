let
    Raw = Csv.Document(File.Contents(DataFolder & "\simulation_results.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"product_id", Int64.Type}, {"product_name", type text}, {"category", type text}, {"policy", type text}, {"sim_days", Int64.Type}, {"units_sold", type number}, {"units_lost", type number}, {"fill_rate", type number}, {"stockout_days", Int64.Type}, {"avg_inventory", type number}, {"n_orders", Int64.Type}, {"holding_cost", type number}, {"ordering_cost", type number}, {"stockout_cost", type number}, {"total_cost", type number}}, "en-US")
in
    Typed
