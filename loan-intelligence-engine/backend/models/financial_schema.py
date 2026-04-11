from pydantic import BaseModel
from typing import Optional, Dict


class RatioResult(BaseModel):
    ratio_name: str
    values: Dict[str, Optional[float]]
    trend: str
    risk_flag: str
    threshold: Optional[float] = None
    sector_median: Optional[float] = None
    benchmark_context: str = ""
    input_citations: Dict[str, Optional[str]] = {}
