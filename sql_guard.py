import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError


class SQLValidationError(ValueError):
    """Raised when a query violates the SQL policy."""


ALLOWED_NODES = {
    "Select",
    "From",
    "Table",
    "TableAlias",
    "Identifier",
    "Column",
    "Alias",
    "Star",
    "Literal",
    "Null",
    "Boolean",
    "Distinct",
    "Where",
    "Group",
    "Having",
    "Order",
    "Ordered",
    "Limit",
    "Offset",
    "Count",
    "Sum",
    "Avg",
    "Min",
    "Max",
    "Round",
    "Abs",
    "Coalesce",
    "Lower",
    "Upper",
    "EQ",
    "NEQ",
    "GT",
    "GTE",
    "LT",
    "LTE",
    "And",
    "Or",
    "Not",
    "Is",
    "Between",
    "In",
    "Like",
    "ILike",
    "Paren",
    "Add",
    "Sub",
    "Mul",
    "Div",
    "Neg",
}


def validate_sql(
    sql: str,
    max_rows: int = 1000,
) -> str:
    """Validate and limit a supported analytical query."""

    if not isinstance(sql, str) or not sql.strip():
        raise SQLValidationError("SQL query cannot be empty.")

    if len(sql) > 8000:
        raise SQLValidationError("SQL query is too long.")

    if not isinstance(max_rows, int) or max_rows < 1:
        raise SQLValidationError("Invalid row limit.")

    try:
        statements = sqlglot.parse(sql, read="duckdb")
    except SqlglotError as error:
        raise SQLValidationError("Invalid SQL syntax.") from error

    if len(statements) != 1:
        raise SQLValidationError(
            "Exactly one SQL statement is required."
        )

    statement = statements[0]

    if not isinstance(statement, exp.Select):
        raise SQLValidationError(
            "Only supported SELECT queries are permitted."
        )

    for node in statement.walk():
        if type(node).__name__ not in ALLOWED_NODES:
            raise SQLValidationError(
                f"Unsupported SQL operation: {type(node).__name__}"
            )

    tables = list(statement.find_all(exp.Table))

    if len(tables) != 1:
        raise SQLValidationError(
            "Exactly one data table is required."
        )

    table = tables[0]

    if (
        not isinstance(table.this, exp.Identifier)
        or table.name.lower() != "data"
        or table.db
        or table.catalog
    ):
        raise SQLValidationError(
            "Only the loaded data table may be queried."
        )

    existing_limit = statement.args.get("limit")

    if existing_limit is None:
        statement = statement.limit(max_rows)

    else:
        value = existing_limit.expression

        if (
            not isinstance(value, exp.Literal)
            or value.is_string
            or not str(value.this).isdigit()
        ):
            raise SQLValidationError(
                "LIMIT must be a non-negative integer."
            )

        if int(value.this) > max_rows:
            statement = statement.limit(max_rows)

    return statement.sql(dialect="duckdb")