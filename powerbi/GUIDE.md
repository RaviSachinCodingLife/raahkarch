Quick way: open dashboard/RaahKharch.pbip and click Home > Refresh. The steps below are only for building by hand.

# Power BI Desktop steps
1. Unzip so this folder is C:\RaahKharch\powerbi (or edit the path in both .m files).
2. Home > Transform data > New source > Blank query > Advanced editor. Paste trips.m, name the query `trips`.
3. Repeat with vehicles.m, name it `vehicles`. Close & Apply.
4. Model view: drag vehicles[Vehicle] to trips[Vehicle] (one to many) if not already linked.
5. Modeling > New measure: add each line of measures.dax, one at a time.
6. View > Themes > Browse for themes > theme.json.
7. Insert > Image > logo.png.
8. Visuals: 4 cards (the first four measures), line chart (Date, Total FASTag Toll), bar chart (vehicles[Vehicle], Total FASTag Toll), slicer (Date).

The data is synthetic sample data, not real toll records.
