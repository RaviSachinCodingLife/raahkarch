let
    Source = Csv.Document(File.Contents("C:\RaahKharch\powerbi\vehicles.csv"), [Delimiter=",", Encoding=65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"Vehicle", type text}, {"Factor", type number}}, "en-US")
in
    Typed
