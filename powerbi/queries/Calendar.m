let
    Dates = List.Combine({sales_daily[date], forecasts[date], backtest_predictions[date]}),
    Start = Date.From(List.Min(Dates)),
    Finish = Date.From(List.Max(Dates)),
    Raw = Table.FromList(List.Dates(Start, Duration.Days(Finish-Start)+1, #duration(1,0,0,0)), Splitter.SplitByNothing(), {"Date"}),
    Year = Table.AddColumn(Raw, "Year", each Date.Year([Date])),
    Month = Table.AddColumn(Year, "Month", each Date.ToText([Date], "yyyy-MM", "en-US")),
    Index = Table.AddColumn(Month, "Month index", each Date.Year([Date])*100+Date.Month([Date])),
    Typed = Table.TransformColumnTypes(Index, {{"Date", type datetime}, {"Year", Int64.Type}, {"Month", type text}, {"Month index", Int64.Type}}, "en-US")
in
    Typed
