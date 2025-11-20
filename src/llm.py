from abc import ABC, abstractmethod

class LLM(ABC):
    
    @abstractmethod
    def score_match(self, keywords: list[str], categories: dict[str, str]) -> dict[str, int] | None:
        pass

    @abstractmethod
    def get_keywords(self, content: str, qtd: int) -> list[str]:
        pass