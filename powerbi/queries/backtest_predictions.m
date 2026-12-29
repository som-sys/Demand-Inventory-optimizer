let
    Raw = Csv.Document(File.Contents(DataFolder & "\backtest_predictions.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"date", type datetime}, {"product_id", Int64.Type}, {"model", type text}, {"forecast", type number}, {"actual", type number}, {"fold", Int64.Type}, {"selected_model", Int64.Type}}, "en-US")
in
    Typed
