"""Natural-language instruction routing for DSFGDL."""

from .designer import Designer


class AskAI:
    def __init__(self, designer: Designer) -> None:
        self.designer = designer

    def handle(self, message: str) -> str:
        if not message.strip():
            raise ValueError("message must not be empty")
        # The first version routes requests to the Designer boundary.
        # Intent classification and Critic routing will be added later.
        return self.designer.create_decoration_plan(message)
