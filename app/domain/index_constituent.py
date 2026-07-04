from pydantic import BaseModel


class IndexConstituent(BaseModel):
    """One row from an index constituent CSV."""

    symbol: str
    isin: str | None = None
    company_name: str | None = None
    series: str = "EQ"
