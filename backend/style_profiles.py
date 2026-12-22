"""Built-in visual style profiles and style-mix normalization for DSFGDL."""
from __future__ import annotations

from typing import Any

STYLE_PROFILES = {
    "Modern Glow": (
        "Use clean geometric framing, controlled neon accents, layered glow, "
        "smooth color transitions, and deliberate negative space. Glow supports "
        "the structure; it must not obscure gameplay or make hazards hard to read."
    ),
    "Extreme Demon": (
        "Use high-detail, high-energy decoration with sharp silhouettes, dense "
        "structural layering, strong contrast, dramatic framing, and precise "
        "micro-details. Keep gameplay routes and hazards visually distinct."
    ),
    "Artistic": (
        "Use expressive composition, distinctive silhouettes, visual rhythm, "
        "intentional asymmetry, thematic motifs, and selective detail. Make the "
        "section feel designed as a composition rather than filled uniformly."
    ),
    "Detailed Tech": (
        "Use engineered forms such as panels, supports, segmented frames, "
        "circuit-like lines, mechanical joints, repeated technical motifs, and "
        "consistent alignment. Keep the construction visually coherent."
    ),
}


def normalize_style_mix(value: Any) -> dict[str, int]:
    """Validate style names and normalize non-negative weights to integer percentages."""
    if value is None:
        value = {"Modern Glow": 100}
    if not isinstance(value, dict) or not value:
        raise ValueError("style_mix must be a non-empty object of style percentages.")

    unknown = [name for name in value if name not in STYLE_PROFILES]
    if unknown:
        raise ValueError("Unknown style(s): " + ", ".join(str(x) for x in unknown))

    weights: dict[str, float] = {}
    for name, raw in value.items():
        if isinstance(raw, bool):
            raise ValueError(f"Style percentage for {name} must be a number from 0 to 100.")
        try:
            weight = float(raw)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Style percentage for {name} must be a number from 0 to 100.") from exc
        if not 0 <= weight <= 100:
            raise ValueError(f"Style percentage for {name} must be from 0 to 100.")
        weights[name] = weight

    total = sum(weights.values())
    if total <= 0:
        raise ValueError("At least one style percentage must be greater than zero.")

    # Largest-remainder rounding keeps the normalized percentages totaling exactly 100.
    exact = {name: weight * 100 / total for name, weight in weights.items()}
    result = {name: int(amount) for name, amount in exact.items()}
    remainder = 100 - sum(result.values())
    order = sorted(exact, key=lambda name: exact[name] - result[name], reverse=True)
    for name in order[:remainder]:
        result[name] += 1

    return {name: result[name] for name in STYLE_PROFILES if result.get(name, 0) > 0}


def describe_style_mix(style_mix: dict[str, int]) -> str:
    return "\n".join(
        f"- {name} ({percentage}%): {STYLE_PROFILES[name]}"
        for name, percentage in style_mix.items()
    )
