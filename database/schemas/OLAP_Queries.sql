/* =====================================================================
   BIDM Project - Stage 3: OLAP Operations & Server Architecture
   Database : NEW_DWH            Schema : dw            Engine : SQL Server
   Model    : Star schema -> Fact_Sales + 5 dimensions
              (Dim_Customer, Dim_Product, Dim_Location, Dim_Order_Details, Dim_Date)
   Measures : Sales (= Price x Quantity), Quantity, order count
   ---------------------------------------------------------------------
   OLAP SERVER ARCHITECTURE: ROLAP  (Relational OLAP on SQL Server)
   Why ROLAP?
     1) The warehouse already lives in SQL Server as a star schema, so the
        "cube" is just the star schema queried with GROUP BY / ROLLUP / CUBE /
        PIVOT. No separate cube has to be built, processed, or kept in sync.
     2) Single source of truth: Python analysis (Stage 4) and the Power BI
        model (Stage 6) read the same dw.* tables, so every stage reports the
        same numbers. A MOLAP cube would be a second copy of the data.
     3) Data is detailed and queryable down to the single order line (10,000
        rows) - drill-down to the lowest grain needs no re-processing.
     4) New data is visible immediately after the ETL load (no cube refresh).
     5) Cost / simplicity: no SSAS installation and no MDX needed; plain T-SQL.
   Trade-off accepted: MOLAP pre-aggregation is faster on very large data, but
   at 10K fact rows every query here is instant. If the warehouse grows to
   millions of rows, a nonclustered columnstore index on dw.Fact_Sales (see
   section 0) gives most of the speed-up and the design becomes a
   ROLAP-with-columnstore setup, without changing any query below.
   HOLAP was considered and rejected: it only pays off when huge detail data
   stays relational while aggregates sit in a cube - unnecessary at this size.
   ===================================================================== */

USE NEW_DWH;
GO

/* ---------------------------------------------------------------------
   0. ROLAP "cube" view: the star schema flattened once, reused by every
      query. Column names follow the schema diagram; if your Dim_Date uses
      different names (e.g. Order_Day_Name) adjust ONLY this view.
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW dw.vw_Sales_Cube
AS
SELECT  f.Sales_Key,
        f.Order_ID,
        f.Price,
        f.Quantity,
        f.Sales,
        d.Date_Key,
        d.Full_Date,
        d.Order_Year,
        d.Order_Quarter,
        d.Order_Month,
        d.Order_Day_Name,
        d.Is_Weekend,
        c.Customer_ID,
        c.Customer_Segment,
        p.Product_ID,
        p.Category,
        l.State,
        l.City,
        l.Zip,
        o.Channel,
        o.Device_Type,
        o.Payment_Method,
        o.Delivery_Status
FROM    dw.Fact_Sales        AS f
JOIN    dw.Dim_Date          AS d ON d.Date_Key         = f.Order_Date_Key
JOIN    dw.Dim_Customer      AS c ON c.Customer_Key     = f.Customer_Key
JOIN    dw.Dim_Product       AS p ON p.Product_Key      = f.Product_Key
JOIN    dw.Dim_Location      AS l ON l.Location_Key     = f.Location_Key
JOIN    dw.Dim_Order_Details AS o ON o.Order_Detail_Key = f.Order_Detail_Key;
GO

/* Optional (only if the warehouse grows): speeds up all aggregations.
CREATE NONCLUSTERED COLUMNSTORE INDEX ncci_Fact_Sales
ON dw.Fact_Sales (Order_Date_Key, Customer_Key, Product_Key, Location_Key,
                  Order_Detail_Key, Quantity, Sales);
*/

/* Sanity check: must return 10000 rows and total Sales = 5,334,932.86 */
SELECT COUNT(*) AS Fact_Rows, SUM(Sales) AS Total_Sales FROM dw.vw_Sales_Cube;
GO


/* =====================================================================
   1. SLICE  - fix ONE dimension to a single value (cuts one "slice")
   Business question: how did the year 2024 perform, by product category?
   Dimension fixed: Date (Order_Year = 2024)
   ===================================================================== */
SELECT  Category,
        COUNT(DISTINCT Order_ID) AS Orders,
        SUM(Quantity)            AS Units_Sold,
        SUM(Sales)               AS Total_Sales
FROM    dw.vw_Sales_Cube
WHERE   Order_Year = 2024                       -- <- the slice
GROUP BY Category
ORDER BY Total_Sales DESC;
GO


/* =====================================================================
   2. DICE   - restrict SEVERAL dimensions to subsets (cuts a sub-cube)
   Business question: for VIP and Returning customers buying Electronics or
   Beauty through Paid Search or Email, what are sales by category/segment?
   Dimensions restricted: Customer, Product, Order_Details
   ===================================================================== */
SELECT  Category,
        Customer_Segment,
        Channel,
        COUNT(DISTINCT Order_ID) AS Orders,
        SUM(Sales)               AS Total_Sales
FROM    dw.vw_Sales_Cube
WHERE   Category         IN ('Electronics', 'Beauty')      -- <- the dice
  AND   Customer_Segment IN ('VIP', 'Returning')
  AND   Channel          IN ('Paid Search', 'Email')
GROUP BY Category, Customer_Segment, Channel
ORDER BY Category, Customer_Segment, Channel;
GO


/* =====================================================================
   3. ROLL-UP - aggregate UP a hierarchy (less detail, more totals)
   3a. Time hierarchy : Month -> Quarter -> Year -> Grand total
   GROUPING() = 1 marks the column that was rolled up in that row.
   ===================================================================== */
SELECT  CASE WHEN GROUPING(Order_Year)    = 1 THEN 'ALL YEARS'    ELSE CAST(Order_Year    AS VARCHAR(4)) END AS Year_Level,
        CASE WHEN GROUPING(Order_Quarter) = 1 THEN 'ALL QUARTERS' ELSE CAST(Order_Quarter AS VARCHAR(2)) END AS Quarter_Level,
        CASE WHEN GROUPING(Order_Month)   = 1 THEN 'ALL MONTHS'   ELSE CAST(Order_Month   AS VARCHAR(2)) END AS Month_Level,
        SUM(Sales)               AS Total_Sales,
        COUNT(DISTINCT Order_ID) AS Orders
FROM    dw.vw_Sales_Cube
GROUP BY ROLLUP (Order_Year, Order_Quarter, Order_Month)
ORDER BY GROUPING(Order_Year), Order_Year,
         GROUPING(Order_Quarter), Order_Quarter,
         GROUPING(Order_Month), Order_Month;
GO

/* 3b. Location hierarchy : City -> State -> Grand total
       HAVING keeps only the rolled-up rows (State totals + grand total) */
SELECT  CASE WHEN GROUPING(State) = 1 THEN 'ALL STATES' ELSE State END AS State_Level,
        CASE WHEN GROUPING(City)  = 1 THEN 'ALL CITIES' ELSE City  END AS City_Level,
        SUM(Sales) AS Total_Sales
FROM    dw.vw_Sales_Cube
GROUP BY ROLLUP (State, City)
HAVING  GROUPING(City) = 1
ORDER BY GROUPING(State), Total_Sales DESC;
GO


/* =====================================================================
   4. DRILL-DOWN - move DOWN a hierarchy (more detail), one level per step
   Path: Year -> Quarter -> Month -> Day, following the strongest period.
   Run the four steps in order; each one adds a level and narrows the filter.
   ===================================================================== */
-- Level 1: Year
SELECT  Order_Year, SUM(Sales) AS Total_Sales
FROM    dw.vw_Sales_Cube
GROUP BY Order_Year
ORDER BY Order_Year;

-- Level 2: Quarter (inside 2024)
SELECT  Order_Year, Order_Quarter, SUM(Sales) AS Total_Sales
FROM    dw.vw_Sales_Cube
WHERE   Order_Year = 2024
GROUP BY Order_Year, Order_Quarter
ORDER BY Order_Quarter;

-- Level 3: Month (inside 2024 Q4)
SELECT  Order_Year, Order_Quarter, Order_Month, SUM(Sales) AS Total_Sales
FROM    dw.vw_Sales_Cube
WHERE   Order_Year = 2024 AND Order_Quarter = 4
GROUP BY Order_Year, Order_Quarter, Order_Month
ORDER BY Order_Month;

-- Level 4: Day (inside December 2024) - lowest level of the Date dimension
SELECT  Full_Date, Order_Day_Name, SUM(Sales) AS Total_Sales, COUNT(DISTINCT Order_ID) AS Orders
FROM    dw.vw_Sales_Cube
WHERE   Order_Year = 2024 AND Order_Month = 12
GROUP BY Full_Date, Order_Day_Name
ORDER BY Full_Date;
GO


/* =====================================================================
   5. PIVOT  - rotate a dimension from rows into columns (cross-tab)
   5a. Sales by Category (rows) x Channel (columns)
   ===================================================================== */
SELECT  Category,
        [Email], [Organic], [Paid Search], [Social],
        ISNULL([Email],0) + ISNULL([Organic],0) + ISNULL([Paid Search],0) + ISNULL([Social],0) AS Total
FROM   (SELECT Category, Channel, Sales FROM dw.vw_Sales_Cube) AS src
PIVOT  (SUM(Sales) FOR Channel IN ([Email], [Organic], [Paid Search], [Social])) AS pvt
ORDER BY Total DESC;
GO

/* 5b. Number of orders by Customer_Segment (rows) x Delivery_Status (columns)
       -> shows delivery-status counts per segment */
       SELECT  Customer_Segment,
        [Delivered], [Shipped], [Pending], [Returned]
FROM   (SELECT Customer_Segment, Delivery_Status, Order_ID FROM dw.vw_Sales_Cube) AS src
PIVOT  (COUNT(Order_ID) FOR Delivery_Status IN ([Delivered], [Shipped], [Pending], [Returned])) AS pvt
ORDER BY Customer_Segment;
GO

/* 5c. Sales by Category (rows) x Quarter (columns), 2024 only.
       NOTE: the data starts on 2024-04-20, so 2024 has no Q1 (shown as 0)
       and Q2 is a partial quarter - do not read Q2 < Q3 as a real decline. */
SELECT  Category,
        ISNULL([1], 0) AS Q1, ISNULL([2], 0) AS Q2, ISNULL([3], 0) AS Q3, ISNULL([4], 0) AS Q4
FROM   (SELECT Category, Order_Quarter, Sales FROM dw.vw_Sales_Cube WHERE Order_Year = 2024) AS src
PIVOT  (SUM(Sales) FOR Order_Quarter IN ([1], [2], [3], [4])) AS pvt
ORDER BY Category;
GO

/* 5d. Sales by Category (rows) x Year-Quarter (columns)
       -> compares category sales across all available quarters in 2024 and 2025 */
SELECT
    Category,
    ISNULL([2024-Q2], 0) AS [2024-Q2],
    ISNULL([2024-Q3], 0) AS [2024-Q3],
    ISNULL([2024-Q4], 0) AS [2024-Q4],
    ISNULL([2025-Q1], 0) AS [2025-Q1],
    ISNULL([2025-Q2], 0) AS [2025-Q2]
FROM
(
    SELECT
        Category,
        CONCAT(Order_Year, '-Q', Order_Quarter) AS YearQuarter,
        Sales
    FROM dw.vw_Sales_Cube
) AS src
PIVOT
(
    SUM(Sales)
    FOR YearQuarter IN (
        [2024-Q2],
        [2024-Q3],
        [2024-Q4],
        [2025-Q1],
        [2025-Q2]
    )
) AS pvt
ORDER BY Category;
GO


/* =====================================================================
   BONUS: CUBE - all combinations of two dimensions in one query
   (sub-totals for Category, for Segment, for both, and the grand total)
   ===================================================================== */
SELECT  CASE WHEN GROUPING(Category)         = 1 THEN 'ALL' ELSE Category         END AS Category_Level,
        CASE WHEN GROUPING(Customer_Segment) = 1 THEN 'ALL' ELSE Customer_Segment END AS Segment_Level,
        SUM(Sales) AS Total_Sales
FROM    dw.vw_Sales_Cube
GROUP BY CUBE (Category, Customer_Segment)
ORDER BY GROUPING(Category), Category, GROUPING(Customer_Segment), Customer_Segment;
GO
