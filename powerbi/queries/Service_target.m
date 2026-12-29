let
    Raw = Table.FromList(List.Transform({180..198}, each _ / 200), Splitter.SplitByNothing(), {"Target"}),
    Typed = Table.TransformColumnTypes(Raw, {{"Target", type number}}, "en-US")
in
    Typed
