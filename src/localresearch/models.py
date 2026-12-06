from dataclasses import dataclass, field

@dataclass
class Doc:
    title: str
    url: str
    text: str = ""
    snippet: str = ""
    source: str = ""
    score: float = 0.0
    meta: dict = field(default_factory=dict)
