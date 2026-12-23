# Styles and Decoration Controls

DSFGDL documents four main decoration styles: Modern Glow, Extreme Demon, Artistic, and Detailed Tech. Styles describe broad visual directions. They are not rigid templates, and style mixing is intended to combine them using proportions chosen by the creator.

## Modern Glow

Modern Glow is described as a clean, geometric style built around controlled glow, gradients, lighting, and polished effects.

### Visual direction

A Modern Glow design may emphasize:
- Clear geometric structures.
- Repeated shapes and aligned details.
- Controlled light accents.
- Smooth color transitions.
- A deliberate foreground/background hierarchy.
- Polished visual effects rather than uncontrolled brightness.

The key word is **controlled**. Glow should help define important shapes and depth. If every object is equally bright, the scene can lose hierarchy and the gameplay may become harder to read.

### When it may be useful

Modern Glow can be a useful primary style when a level needs a clean, modern, luminous appearance. It can also work as a secondary influence in a technical or artistic environment, adding lighting and polish without changing the entire design language.

### Review considerations

Check whether glow accents guide the eye, whether important gameplay remains readable, and whether gradients support the scene rather than competing with it.

## Extreme Demon

Extreme Demon is described as a dense and intricate style with detailed block designs, machinery, and dramatic visual effects.

### Visual direction

This style can guide:
- Dense structures.
- Elaborate block designs.
- Intricate mechanical details.
- Layered visual compositions.
- Dramatic contrast and effects.
- Strong visual intensity.

Density should still be intentional. A highly detailed scene can become confusing if the gameplay route, hazards, and foreground are not visually separated.

### When it may be useful

Extreme Demon can be appropriate when the creator wants a visually intense, complex, and highly detailed level. It can also be mixed into another style to add complexity to selected structures.

### Review considerations

Look for repeated detail that does not add value, visual clutter around hazards, and inconsistent levels of complexity. A dense style does not mean every part of every section should be filled.

## Artistic

Artistic is described as an atmospheric style focused on scenery, creative compositions, and distinctive visual themes.

### Visual direction

An Artistic direction may prioritize:
- Environment and atmosphere.
- A recognizable visual theme.
- Scenic compositions.
- Intentional negative space.
- Strong color relationships.
- Distinctive visual motifs.

The objective is not simply to add more objects. A carefully composed scene may use open space to create scale, mood, or focus.

### When it may be useful

Artistic can be useful when the level should feel like a place or environment rather than a sequence of decorated obstacles. It can also complement Modern Glow or Detailed Tech by adding atmosphere and larger environmental forms.

### Review considerations

Check whether the scene communicates a coherent theme, whether visual motifs repeat meaningfully, and whether the composition remains clear during gameplay.

## Detailed Tech

Detailed Tech is described as a futuristic style featuring machinery, layered structures, technical components, and complex mechanical details.

### Visual direction

This style may guide:
- Mechanical assemblies.
- Layered structural forms.
- Technical-looking components.
- Repeated modules and connectors.
- Futuristic environmental details.
- Complex but organized compositions.

Technical detail should have a visual logic. Components should appear to belong to the same system, rather than being unrelated shapes placed next to each other.

### When it may be useful

Detailed Tech can support industrial, futuristic, laboratory, or machine-themed levels. It can also be combined with Artistic to create a more atmospheric technical environment.

### Review considerations

Look for coherent construction, consistent scale, repeated design language, and a clear distinction between major structures and small supporting details.

## Style mixing

Style mixing combines influences using user-defined proportions. The README emphasizes that these proportions guide the overall direction; they are not quotas for generating specific objects.

A mix should answer questions such as:
- Which style should dominate the overall scene?
- Which style should influence the block design?
- Which style should influence lighting?
- Which style should influence the environment?
- Should the level remain consistent, or should different sections emphasize different styles?

### Example mixes

These examples are conceptual only. They do not prescribe exact default values or numeric percentages.

**Clean luminous environment:** Modern Glow is dominant, with Artistic influence for atmosphere.

**Mechanical intensity:** Detailed Tech is dominant, with Extreme Demon influence for intricate structures.

**Scenic futuristic world:** Artistic and Detailed Tech are both prominent, with Modern Glow used for lighting accents.

**High-detail modern structure:** Modern Glow and Extreme Demon both influence the design, with a smaller Detailed Tech influence for mechanical components.

## Detail

Detail concerns the complexity and elaboration of decoration. More detail may mean additional layers, smaller supporting shapes, more elaborate block design, or more visual accents.

Higher detail is not always better. Too much detail can:
- Make gameplay harder to read.
- Increase object count.
- Create visual noise.
- Make repeated structures inconsistent.
- Reduce performance on weaker devices.

A useful detail setting should match the section's role. A major drop or centerpiece may justify more detail than a short transition.

## Density

Density concerns how much decoration occupies the available visual space. It is different from detail: a small number of highly elaborate structures can have high detail but low density, while many simple objects can create high density with modest detail.

Use density to control how filled the scene feels. Preserve open space where the gameplay needs visual clarity.

## Object budgets

Object budgets are intended to help manage complexity. They can be used to set a limit or target for the amount of generated decoration. The public documentation does not specify exact budget units, automatic allocation rules, or numeric limits.

A good budget strategy should consider:
- The length of the section.
- The complexity of the chosen style.
- The target device.
- Existing object count.
- Whether the section contains complex gameplay.
- Whether the level needs a performance-friendly result.

Do not assume that a specific object count is universally safe. Rendering performance depends on more than the raw number of objects.

## Low Detail Mode organization

The project identifies LDM organization as a decoration control. The goal is to organize generated decoration so that a lower-detail presentation can be supported.

The public documentation does not define the exact object-flagging or grouping implementation. Until the feature is implemented and verified, do not assume that all generated objects are automatically assigned to LDM groups or that an LDM preview is available.

When reviewing LDM behavior, compare the normal and low-detail presentations. Confirm that essential visual structure remains, gameplay remains readable, and removing optional detail does not leave broken-looking gaps.

## Choosing controls together

The controls interact:
- A dense style with high detail can create a large object count.
- A low-density Artistic section may need fewer objects but more deliberate composition.
- Modern Glow may use lighting effects that need careful performance review.
- Detailed Tech can become visually noisy if every component receives equal detail.
- An object budget may require reducing detail, density, or both.

The best result is not necessarily the most complex result. Aim for a coherent style, readable gameplay, and performance appropriate to the target device.

## Style review checklist

- [ ] Is the dominant style clear?
- [ ] Do secondary styles complement rather than contradict it?
- [ ] Is the palette coherent?
- [ ] Are repeated motifs consistent?
- [ ] Does detail support the composition?
- [ ] Is density appropriate for the gameplay?
- [ ] Are object budgets respected?
- [ ] Is LDM organization correct where supported?
- [ ] Does the section connect visually to its neighbors?
- [ ] Does the result remain readable in motion?
