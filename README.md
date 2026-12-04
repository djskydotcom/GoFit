# GoFit // ゴーフィット

**PROTOTYPE 0003 // 試作計画 0003**  
**DEVELOPMENT / ADJUSTMENT PHASE // 開発・調整工程**  
**BUILD 1.3.9**

GoFit is a compact Windows image-composition utility for quickly fitting, positioning, masking, and exporting images for common social-media and entertainment aspect ratios.

The project started as a deliberately small glyph-mask proof of concept. It has grown into a lightweight visual compositor while keeping the original goal intact: make unusual image layouts quickly without turning the application into a full graphics editor.

> **Modern function inside an imaginary Japanese prototype workstation.**

---

## Current Capabilities

### Image and Canvas

- Open an image and place it on a target canvas.
- Common output presets including **16:9, 9:16, 1:1, and 4:5**.
- Contain and Cover canvas behavior.
- Solid-color and image-derived canvas backgrounds.
- Background blur, darkness, zoom, and gradient controls.
- Independent source-image positioning, zoom, and rotation.
- Reset image transform.
- Export the finished composition as PNG.

### Direct Canvas Controls

GoFit uses a consistent direct-manipulation scheme:

```text
LEFT-DRAG   → MOVE
WHEEL       → SCALE / ZOOM
RIGHT-DRAG  → ROTATE
```

When glyph masking is enabled, those controls manipulate the selected mask layer.

When glyph masking is disabled, those controls manipulate the source image.

Additional image controls remain available while editing masks:

```text
ALT + LEFT-DRAG       → Move image
CTRL + WHEEL          → Zoom image
CTRL + SHIFT + WHEEL  → Rotate image
ALT + RIGHT-DRAG      → Rotate image
```

---

## Glyph Masks

- Load a TTF or OTF font.
- Use a glyph as an image visibility mask.
- Scale, position, rotate, stretch, and invert the glyph.
- Add borders around glyph masks.
- Inspect mask outlines, bounds, and debug views.
- Generate automatic mask copies using row, column, and grid layouts.
- Apply spacing, scale steps, and rotation steps to generated copies.
- Convert generated copies into independently editable mask layers.

---

## Mask Layers

GoFit supports multiple editable mask layers.

Layers can be:

- Added
- Duplicated
- Deleted
- Reordered
- Renamed
- Shown or hidden
- Combined into the composition

Generated mask-copy patterns can be converted into individual mask layers so every resulting glyph can be positioned, resized, rotated, renamed, hidden, reordered, duplicated, or deleted independently.

The Mask Layers panel can collapse into a narrow vertical instrument rail when layer editing is not needed.

---

## Workflow and Interface

Major tool groups use progressive disclosure and can be collapsed without changing their state.

Current collapsible areas include:

- Canvas Background
- Image Transform
- Glyph Mask
- View / Guides
- Mask Layers panel

A canvas status strip identifies the current manipulation target, for example:

```text
EDITING: IMAGE
```

or:

```text
EDITING: MASK 02
```

The status area also summarizes the current direct controls.

---

## Image Technical Information

The canvas instrumentation area displays source and output information such as:

```text
SOURCE: photo.png · 4032×3024 · RGBA · 8-bit/ch · 4.8 MB
OUTPUT: 1600×900 · 16:9 · PNG
```

Hovering the source filename reveals the source folder and provides a **COPY FOLDER PATH** action.

Only the containing folder is copied, not the filename. This makes it easy to paste the image location into another tool or terminal.

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |
| `Ctrl+D` | Duplicate selected mask layer |
| `Delete` | Delete selected mask layer |
| Arrow keys | Fine nudge active image/mask |
| `Shift` + Arrow keys | Larger nudge |
| `R` | Reset selected mask controls |
| `0` | Reset image transform |

Keyboard editing shortcuts are suppressed while typing in text, numeric, and combo-box controls.

---

## Run on Windows

```powershell
cd "PATH\TO\GoFit"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py app.py
```

If the environment already contains the required packages, simply run:

```powershell
py app.py
```

---

## Project Identity

GoFit belongs to a family of experimental utilities using a permanent project/catalog number.

```text
PROTOTYPE 0003 = GoFit
BUILD 1.3.9    = current software revision
```

The word **PROTOTYPE** describes the project family rather than software maturity. GoFit can remain PROTOTYPE 0003 regardless of how mature the application becomes.

Earlier and future tools can use the same catalog system, for example:

```text
PROTOTYPE 0001 // GoGrabFrame
PROTOTYPE 0003 // GoFit
PROTOTYPE 0004 // ...
```

---

## UI Theme

The interface uses a restrained Japanese experimental-workstation aesthetic:

- Dark blue-black equipment surfaces
- Mint/cyan instrumentation accents
- Salmon attention highlights
- Thin technical lines and separators
- Compact controls
- Monospaced technical typography
- English-first functional controls
- Japanese engineering-style annotations for identity and atmosphere
- Collapsible subsystems and instrument rails
- Useful technical metadata rather than decorative pseudo-data

The interface is intentionally **not** generic cyberpunk, vaporwave, or a fully bilingual UI. Retro styling should add character without making the application harder to use.

See **`PROTOTYPE UI Theme README.md`** for the broader design language used by the PROTOTYPE project family.

---

## Repository / Development Notes

GoFit was developed incrementally through a series of small working builds. Historical upgrade scripts, version-specific READMEs, and backup application files can be moved into `_archive` once a build is consolidated.

The active project root should stay relatively small:

```text
GoFit/
├── app.py
├── requirements.txt
├── README.md
├── PROTOTYPE UI Theme README.md
└── _archive/
```

Going forward, prefer clean consolidated `app.py` builds while source control preserves implementation history.

---

## Current Status

**PROTOTYPE 0003 // BUILD 1.3.9** is the current usability and workspace-design checkpoint.

The original experiment has been proven: arbitrary font glyphs work well as reusable image masks. The project has since expanded into image transforms, generated mask patterns, editable mask layers, direct canvas manipulation, technical instrumentation, and a reusable PROTOTYPE-family interface language.
