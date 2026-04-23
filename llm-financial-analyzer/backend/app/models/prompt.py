from dataclasses import dataclass


@dataclass(slots=True)
class PromptTemplateRecord:
    id: str
    name: str
    content: str
