# PROTOTYPE UI Theme

> **Modern function inside an imaginary Japanese prototype workstation.**

Current reference implementation: **GoFit // PROTOTYPE 0003 // BUILD 1.3.9**

This document defines the shared visual and interaction language for the **PROTOTYPE 000x** family of small tools. It is not a strict component library. It is a design target: technical, compact, slightly strange, and useful first.

---

## 1. Design Concept

The interface should evoke a late-1980s/1990s Japanese experimental engineering workstation that somehow survived into modern software.

The visual language combines:

- Technical, utilitarian layouts
- Dark instrument-panel surfaces
- Thin, precise colored lines
- Mint/cyan instrumentation color
- Warm salmon highlights
- Monospaced technical typography
- Japanese used as engineering/atmospheric nomenclature, not full localization
- Project and build numbers treated like equipment designations
- Restrained retro-futurism rather than neon cyberpunk

The goal is an interface that feels **built by engineers, but cared about by a designer**.

---

## 2. Prototype Identity System

`PROTOTYPE` identifies the **project**, not the maturity of the software.

Examples:

- `PROTOTYPE 0001 // GoGrabFrame`
- `PROTOTYPE 0003 // GoFit`
- `PROTOTYPE 0004 // future project`

Once assigned, a prototype number stays with that project.

Software revisions use a separate build number:

```text
BUILD 1.3.9
```

Therefore:

- **PROTOTYPE 0003** = permanent project/catalog identity
- **BUILD 1.3.9** = evolving software revision

A mature application can remain a `PROTOTYPE` forever. The word is part of the catalog system, not a warning that the software is unfinished.

---

## 3. Primary Branding

### Product identity

```text
GoFit // ゴーフィット
```

The English product name remains immediately recognizable. Japanese reinforces the design language without requiring the functional application to be bilingual.

### Engineering designation

A reference designation is:

```text
PROTOTYPE 0003 // 試作計画 0003
DEVELOPMENT / ADJUSTMENT PHASE // 開発・調整工程
BUILD 1.3.9
```

This text should feel at home in the corner of a schematic, diagnostic terminal, prototype equipment panel, or engineering drawing.

---

## 4. Language Rule

### Functional UI stays primarily English

Examples:

- Open Image
- Canvas Background
- Image Transform
- Enable Glyph Mask
- Mask Layers
- Save Image
- Show / Hide
- Rename

Clarity wins over theming.

### Japanese is atmospheric

Japanese works best in:

- Product identity
- Project designations
- Subsystem labels
- Schematic-style annotations
- Decorative technical markings

Examples:

```text
GoFit // ゴーフィット
MASK LAYERS // マスク
PROTOTYPE 0003 // 試作計画 0003
```

Japanese should feel like part of an equipment labeling system, not translated help text.

---

## 5. Color Language

### Mint / Cyan

Primary instrumentation color.

Use for:

- Titles
- Important outlines
- Section markers
- Technical accents
- Schematic lines
- Selected technical information

Think **cool phosphor / instrumentation**, not glowing neon.

### Salmon / Warm Accent

Attention color used sparingly.

Use for:

- Active editing state
- Selected or interactive technical information
- Image bounds
- Interactive filename/path affordances
- Other focused highlights

Salmon says: **look here**.

### Surfaces

Prefer very dark blue-black instead of pure black.

The visual reference is closer to:

- Equipment chassis
- Dark CAD workstation
- Instrument panel
- Subdued editor surface

Use small shifts in dark surface values to establish hierarchy instead of surrounding everything with obvious cards.

### Body Text

Use soft off-white or light gray.

Reserve bright pure white for genuinely high-emphasis content.

---

## 6. Typography

The primary visual language is **monospaced technical typography**.

Current reference font:

```text
Consolas
```

Use monospaced typography especially for:

- Product titles
- Technical labels
- Status information
- Prototype/build identifiers
- Subsystem headings
- Schematic annotations
- Metadata

Large titles should be bold. Small metadata should remain compact.

Standard system UI fonts are acceptable for ordinary controls when they improve readability.

---

## 7. Lines and Geometry

Lines are a core part of the visual language.

Prefer:

- Thin dividers
- Mint/cyan outlines
- Fine separators
- Square or only lightly softened geometry
- Compact buttons
- Narrow disclosure controls

Avoid:

- Oversized rounded cards
- Pill-shaped everything
- Heavy shadows
- Glassmorphism
- Excessive gradients in application chrome

The interface should look **assembled, not inflated**.

---

## 8. Panels and Progressive Disclosure

Major subsystems should collapse when practical.

Examples:

```text
CANVAS BACKGROUND ▼
IMAGE TRANSFORM ▼
ENABLE GLYPH MASK ▼
VIEW / GUIDES ▶
```

Collapsing a section hides its controls **without changing its state**.

This serves two purposes:

1. It keeps complex tools manageable.
2. It gives the interface the feeling of a workstation whose subsystems can be put away when not needed.

### Complexity should appear only when relevant

A simple workflow should remain visually simple:

1. Open image
2. Choose output
3. Manipulate image
4. Enable masking if needed
5. Expand mask controls when needed
6. Open Layers when multiple objects are needed

The application may be sophisticated without permanently looking complicated.

---

## 9. Side Rails

Large secondary panels may collapse into **instrument rails**.

The Mask Layers panel is the reference implementation.

### Expanded

```text
MASK LAYERS // マスク
```

### Collapsed

Use the same heading rotated vertically as a single typographic element rather than stacking individual characters.

The collapsed rail should:

- Preserve the same typography and visual weight as the expanded heading
- Stay narrow
- Keep a directional expand control visible
- Remain visually balanced and vertically centered
- Look like a subsystem tab on physical equipment

Collapsing the rail must not alter application state.

---

## 10. Canvas Philosophy

The image is the center of attention.

UI chrome should frame the canvas without overpowering it.

Direct manipulation follows a physical consistency:

```text
LEFT-DRAG   → MOVE
WHEEL       → SCALE / ZOOM
RIGHT-DRAG  → ROTATE
```

The active object determines what those actions manipulate.

Examples:

```text
EDITING: IMAGE
```

or:

```text
EDITING: MASK 02
```

The interface should always make it reasonably clear what object the workstation currently considers active.

---

## 11. Status Instrumentation

The canvas status area acts as instrumentation, not another toolbar.

Useful information includes:

```text
EDITING: MASK 02
Left-drag Move · Wheel Scale · Right-drag Rotate
```

Technical metadata can include:

```text
SOURCE: photo.png · 4032×3024 · RGBA · 8-bit/ch · 4.8 MB
OUTPUT: 1600×900 · 16:9 · PNG
```

The metadata should be useful but visually subordinate to the canvas.

The software is allowed to expose what is happening under the hood. That technical transparency is part of the character of the UI.

---

## 12. Secondary Interactions

Small secondary interactions can reward exploration when they remain discoverable and useful.

Example: the source filename can act as an interactive technical label.

Hovering the filename can reveal:

```text
SOURCE FOLDER
P:\Main\mySoft\GoFit\Images

[COPY FOLDER PATH]
```

Such interactions should feel like accessing secondary instrumentation rather than encountering hidden functionality.

Do not hide essential workflows purely for cleverness.

---

## 13. Motion

Animation should suggest **mechanical UI movement**, not entertainment.

Good:

- Short slide open/close
- Restrained panel transitions
- Approximately 100–200 ms
- No unnecessary image/compositing rerenders during UI-only animation

Avoid:

- Bouncing
- Elastic movement
- Flashy fades
- Continuous decorative animation
- Motion without functional meaning

A subsystem opens. A panel slides away. The interaction ends.

---

## 14. What the Theme Is Not

The PROTOTYPE theme is **not**:

- Generic cyberpunk
- Vaporwave
- Arcade UI
- Anime imitation
- Japanese text everywhere
- CRT distortion everywhere
- Faux military cosplay
- Random numbers added only to look technical
- Deliberately difficult retro software

The intended mixture is:

> **Experimental equipment + industrial design + old engineering software + modern usability**

Retro elements provide character. They should never make the software worse to use.

---

## 15. Reusable PROTOTYPE Family Rules

Future PROTOTYPE tools should preserve these constants where appropriate.

### Identity

```text
PROTOTYPE 000X
```

### Revision

```text
BUILD X.X.X
```

### Product Header

```text
Product // Japanese treatment
```

### Engineering Annotation

```text
ENGLISH DESIGNATION // 日本語指定
```

### Core Palette

```text
Dark chassis
+ mint instrumentation
+ salmon attention color
```

### Typography

Monospaced technical headings and metadata.

### Layout

Thin lines, instrument panels, compact controls, and collapsible subsystems.

### Philosophy

> **Modern function inside an imaginary Japanese prototype workstation.**

---

## 16. Reference Project

Current reference implementation:

```text
GoFit // ゴーフィット
PROTOTYPE 0003 // 試作計画 0003
DEVELOPMENT / ADJUSTMENT PHASE // 開発・調整工程
BUILD 1.3.9
```

GoFit is not the definition of the theme, but it is currently the clearest working reference for how the PROTOTYPE family should feel.
