from dataclasses import dataclass


@dataclass(frozen=True)
class BenchmarkCase:
    case_id: str
    category: str
    question: str
    reference_sql: str
    ordered: bool = False


BENCHMARK_CASES = [
    BenchmarkCase(
        "Q01",
        "aggregation",
        "How many sales records are in the dataset?",
        "SELECT COUNT(*) FROM data",
    ),
    BenchmarkCase(
        "Q02",
        "aggregation",
        "What is the total revenue?",
        "SELECT SUM(Revenue) FROM data",
    ),
    BenchmarkCase(
        "Q03",
        "aggregation",
        "What is the total profit?",
        "SELECT SUM(Profit) FROM data",
    ),
    BenchmarkCase(
        "Q04",
        "aggregation",
        "What is the total cost?",
        "SELECT SUM(Cost) FROM data",
    ),
    BenchmarkCase(
        "Q05",
        "aggregation",
        "How many units were sold in total?",
        "SELECT SUM(Units_Sold) FROM data",
    ),
    BenchmarkCase(
        "Q06",
        "statistics",
        "What is the average revenue per sales record?",
        "SELECT AVG(Revenue) FROM data",
    ),
    BenchmarkCase(
        "Q07",
        "statistics",
        "What is the highest revenue for a single sales record?",
        "SELECT MAX(Revenue) FROM data",
    ),
    BenchmarkCase(
        "Q08",
        "statistics",
        "What is the minimum profit for a sales record?",
        "SELECT MIN(Profit) FROM data",
    ),
    BenchmarkCase(
        "Q09",
        "distinct",
        "How many distinct products are there?",
        "SELECT COUNT(DISTINCT Product) FROM data",
    ),
    BenchmarkCase(
        "Q10",
        "distinct",
        "How many different regions are represented?",
        "SELECT COUNT(DISTINCT Region) FROM data",
    ),
    BenchmarkCase(
        "Q11",
        "grouping",
        "Show each region and its total revenue.",
        """
        SELECT Region, SUM(Revenue)
        FROM data
        GROUP BY Region
        """,
    ),
    BenchmarkCase(
        "Q12",
        "grouping",
        "Show each category and its total profit.",
        """
        SELECT Category, SUM(Profit)
        FROM data
        GROUP BY Category
        """,
    ),
    BenchmarkCase(
        "Q13",
        "grouping",
        "Show each product and its total units sold.",
        """
        SELECT Product, SUM(Units_Sold)
        FROM data
        GROUP BY Product
        """,
    ),
    BenchmarkCase(
        "Q14",
        "grouping",
        "Show each sales representative and their total revenue.",
        """
        SELECT Sales_Rep, SUM(Revenue)
        FROM data
        GROUP BY Sales_Rep
        """,
    ),
    BenchmarkCase(
        "Q15",
        "grouping",
        "Show each customer segment and its total revenue.",
        """
        SELECT Customer_Segment, SUM(Revenue)
        FROM data
        GROUP BY Customer_Segment
        """,
    ),
    BenchmarkCase(
        "Q16",
        "filtering",
        "What is the total revenue in the North region?",
        """
        SELECT SUM(Revenue)
        FROM data
        WHERE Region = 'North'
        """,
    ),
    BenchmarkCase(
        "Q17",
        "filtering",
        "How many sales records belong to the North region?",
        """
        SELECT COUNT(*)
        FROM data
        WHERE Region = 'North'
        """,
    ),
    BenchmarkCase(
        "Q18",
        "ranking",
        "Which region has the highest total revenue? "
        "Return the region and revenue.",
        """
        SELECT Region, SUM(Revenue) AS total_revenue
        FROM data
        GROUP BY Region
        ORDER BY total_revenue DESC, Region ASC
        LIMIT 1
        """,
        ordered=True,
    ),
    BenchmarkCase(
        "Q19",
        "ranking",
        "Show the top three products by total profit in "
        "descending order. Return product and profit.",
        """
        SELECT Product, SUM(Profit) AS total_profit
        FROM data
        GROUP BY Product
        ORDER BY total_profit DESC, Product ASC
        LIMIT 3
        """,
        ordered=True,
    ),
    BenchmarkCase(
        "Q20",
        "grouping",
        "Show each region and its average revenue per record.",
        """
        SELECT Region, AVG(Revenue)
        FROM data
        GROUP BY Region
        """,
    ),
]