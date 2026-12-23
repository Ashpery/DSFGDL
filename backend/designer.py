"""Designer boundary. Real level-object generation is not implemented yet."""

from .provider import AIProvider


class Designer:
    def __init__(self, provider: AIProvider) -> None:
        self.provider = provider

    def create_decoration_plan(self, instruction: str) -> str:
        """Request a plan from the configured model; does not edit a level."""
        if not instruction.strip():
            raise ValueError("instruction must not be empty")
        result = self.provider.generate(
            "Create a Geometry Dash decoration plan. Do not alter gameplay. "
            f"User instruction: {instruction.strip()}"
        )
        return result.text
