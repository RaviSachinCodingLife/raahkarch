let
    Source = Csv.Document(File.Contents("C:\RaahKharch\powerbi\trips.csv"), [Delimiter=",", Encoding=65001]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"TripID", Int64.Type}, {"Date", type date}, {"Vehicle", type text},
        {"DistanceKm", type number}, {"Plazas", Int64.Type}, {"FastagToll", type number}, {"UpiToll", type number}}, "en-US")
in
    Typed
