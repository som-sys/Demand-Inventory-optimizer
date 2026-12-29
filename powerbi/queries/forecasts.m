let
    Raw = Csv.Document(File.Contents(DataFolder & "\forecasts.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"date", type datetime}, {"product_id", Int64.Type}, {"forecast", type number}, {"forecast_lower", type number}, {"forecast_upper", type number}}, "en-US")
in
    Typed
