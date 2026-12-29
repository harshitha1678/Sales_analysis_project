// ============================================================================
// Power Query (M) Data Cleaning Reference Script
// Equivalent to our Python Pandas preprocessing pipeline.
// Paste into Power BI Desktop -> Transform Data -> Advanced Editor
// ============================================================================

let
    // Update the path to match your local repository location
    Source = Csv.Document(
        File.Contents("C:\Users\karth\.gemini\antigravity\scratch\sales-data-analysis\data\raw_sales_data.csv"),
        [Delimiter = ",", Columns = 21, Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    ChangedTypes = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"Order_ID", type text},
            {"Order_Date", type date},
            {"Ship_Date", type date},
            {"Customer_ID", type text},
            {"Customer_Segment", type text},
            {"Region", type text},
            {"Country", type text},
            {"City", type text},
            {"Category", type text},
            {"Sub_Category", type text},
            {"Product_Name", type text},
            {"Sales_Rep", type text},
            {"Channel", type text},
            {"Quantity", Int64.Type},
            {"Unit_Price", type number},
            {"Discount", type number},
            {"Revenue", type number},
            {"Cost", type number},
            {"Profit", type number},
            {"Payment_Method", type text},
            {"Shipping_Mode", type text}
        }
    ),
    TrimText = Table.TransformColumns(
        ChangedTypes,
        {
            {"Category", each Text.Proper(Text.Trim(_)), type text},
            {"City", each Text.Proper(Text.Trim(_)), type text},
            {"Region", Text.Trim, type text},
            {"Sales_Rep", Text.Trim, type text}
        }
    ),
    RemovedDuplicates = Table.Distinct(TrimText),
    ReplaceNullRegion = Table.ReplaceValue(
        RemovedDuplicates, null, "Unknown", Replacer.ReplaceValue, {"Region"}
    ),
    AddShippingDays = Table.AddColumn(
        ReplaceNullRegion,
        "Shipping_Days",
        each Duration.Days([Ship_Date] - [Order_Date]),
        Int64.Type
    ),
    AddProfitMargin = Table.AddColumn(
        AddShippingDays,
        "Profit_Margin_Pct",
        each if [Revenue] > 0 then [Profit] / [Revenue] else 0,
        Percentage.Type
    )
in
    AddProfitMargin
