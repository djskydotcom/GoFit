# GoFit // ゴーフィット

**PROTOTYPE 0003 // 試作計画 0003**  
**DEVELOPMENT / ADJUSTMENT PHASE // 開発・調整工程**  
**BUILD 1.6.6**

GoFit is a compact Windows image-composition utility for quickly fitting, positioning, masking, isolating, repairing, and exporting images for common social-media and entertainment aspect ratios.

The project began as a deliberately small glyph-mask proof of concept. It has grown into a lightweight visual compositor while keeping the original idea intact: make unusual image layouts quickly without turning the application into a full graphics editor.

> **Modern function inside an imaginary Japanese prototype workstation.**
>
> **Fit the image. Break the rectangle.**

---

## Current Capabilities

### Image and Canvas

- Open an image and place it on a target canvas.
- Common output presets including **16:9, 9:16, 1:1, and 4:5**.
- Contain and Cover canvas behavior.
- Solid-color, gradient, transparent, mirrored, blurred, and image-derived canvas backgrounds.
- Background blur, darkness, and zoom controls.
- Independent source-image positioning, zoom, and rotation.
- Perspective-style skew and 3D card-turn controls.
- Reset image transforms.
- Export the finished composition as PNG.

### Direct Canvas Controls

GoFit uses a consistent direct-manipulation scheme:

```text
LEFT-DRAG   → MOVE
WHEEL       → SCALE / ZOOM
RIGHT-DRAG  → ROTATE
```

When glyph masking is enabled, these controls manipulate the selected mask layer. When glyph masking is disabled, they manipulate the source image.

Additional image controls remain available while editing masks:

```text
ALT + LEFT-DRAG       → Move image
CTRL + WHEEL          → Zoom image
CTRL + SHIFT + WHEEL  → Rotate image
ALT + RIGHT-DRAG      → Rotate image
CTRL + RIGHT-DRAG     → Perspective
CTRL + ALT + RIGHT    → 3D turn
```

The status strip beneath the canvas changes with the current editing mode so the relevant controls remain visible while working.

---

## Glyph Masks

One of GoFit's original ideas is treating font glyphs as reusable visual shapes rather than simply as text.

- Load a TTF or OTF font.
- Browse a glyph library and favorite useful shapes.
- Use a glyph as an image visibility mask.
- Scale, position, rotate, stretch, reveal, and invert the glyph.
- Adjust glyph opacity.
- Add solid, scalloped, or repeated-glyph borders.
- Control border placement and decoration geometry.
- Inspect mask outlines, bounds, grids, and debug views.
- Generate automatic mask copies using row, column, and grid layouts.
- Apply spacing, scale steps, and rotation steps to generated copies.
- Convert generated copies into independently editable mask layers.

---

## Mask Layers

GoFit supports multiple independently editable mask layers.

Layers can be:

- Added
- Duplicated
- Deleted
- Reordered
- Renamed
- Shown or hidden
- Combined using Add, Subtract, and Intersect operations

Generated mask-copy patterns can be converted into individual mask layers so every resulting glyph can be positioned, resized, rotated, renamed, hidden, reordered, duplicated, or deleted independently.

The Mask Layers panel can collapse into a narrow vertical instrument rail when layer editing is not needed.

---

## Experimental Subject Isolation

GoFit includes an optional local AI-assisted subject-isolation module powered by **rembg** and **ONNX Runtime**.

The subsystem is presented as a distinct **LOCAL AI // OPTIONAL MODULE** and remains collapsed until needed.

Available model profiles include:

- Fast Draft
- Everyday / General
- Balanced / General
- Best Quality
- Portrait
- Illustration

Optional processing controls include:

- Refine hair / soft edges
- Clean generated mask
- Remove edge color fringe

GoFit retains the original image when isolation is performed. After segmentation, the generated mask can be used to:

- Keep the subject.
- Keep the background by inverting the subject mask.
- Export the segmentation mask as a PNG.
- Restore the original source image.
- Manually repair the AI-generated mask.

AI model files are downloaded locally when required rather than being bundled with the GoFit application package.

---

## Mask Repair

The AI-generated segmentation mask can be repaired directly on the canvas without rerunning the model.

### Repair Modes

```text
ERASE    → remove alpha / make transparent
RESTORE  → restore alpha / make visible
```

Holding **Alt** while painting temporarily reverses the active operation.

### Brush Shapes

GoFit includes four repair-tip geometries:

- **Circle**
- **Square**
- **Curve In**
- **Curve Out**

Square and curved tips can be rotated. The cursor previews the actual brush geometry, current size, rotation, and hardness rather than displaying a generic circular outline.

### Brush Controls

```text
Brush size    1–4000 source-image pixels
Hardness      0–100%
Strength      1–100%
Brush angle   -180° to +180°
```

This allows both large-area cleanup and very small edge corrections.

### Repair Views

Mask Repair provides three inspection modes:

- **Image**
- **Overlay**
- **Mask**

Overlay view highlights removed regions while Mask view exposes the segmentation mask directly.

### Precision Navigation

Repair navigation changes only the editing viewport. It does not alter the composition or exported image.

```text
LEFT-DRAG             Paint mask
ALT + LEFT-DRAG       Temporarily reverse Erase / Restore
WHEEL                  Brush size
SHIFT + WHEEL          Fine brush-size adjustment
CTRL + WHEEL           Repair-view zoom
MIDDLE-DRAG            Pan repair view
SHIFT + LEFT-DRAG      Pan repair view
SPACE + LEFT-DRAG      Pan repair view
RIGHT-DRAG             Rotate brush tip
```

Repair-view zoom ranges from **25% to 1600%** and includes dedicated **−**, **+**, and **FIT** controls.

Mask Repair maintains its own stroke undo/redo history and can reset manual changes back to the original AI-generated mask.

---

## Local AI Model Storage

Because segmentation models can consume substantial disk space, GoFit exposes their local storage rather than hiding it from the user.

Open:

```text
? HELP → AI MODEL STORAGE
```

The storage panel can:

- Show downloaded model files.
- Show individual model-file sizes.
- Show total local model storage.
- Display the model-storage location.
- Open the model folder.
- Copy the model folder path.
- Remove selected model files.
- Remove all downloaded model files.

Before downloading a model that is not already present, GoFit explains that the model is a separate local download and that it can be removed later from the Help Center.

Removing a model does not remove GoFit. If that model is selected again later, it will need to be downloaded again.

---

## Help and Contextual Guidance

The **?** control opens the GoFit Help Center.

It includes:

- Quick Start
- AI Model Storage
- About

The GoFit robot artwork is used throughout the application's identity and Help interface.

The status strip beneath the canvas changes with the current editing target. For example:

```text
EDITING: IMAGE
```

```text
EDITING: MASK 02
```

```text
EDITING: AI MASK // ERASE
```

The accompanying shortcut text changes at the same time, providing a compact reminder of what the mouse and modifier keys currently do.

---

## Startup

GoFit uses a lightweight startup screen while the workstation initializes.

The startup indicator uses the GoFit visual language rather than a conventional progress bar: a central square expands toward an outer rectangular frame while the PROTOTYPE palette cycles through the animation.

The local AI subsystem is checked in a background thread so optional AI initialization does not need to block normal interface startup.

---

## Image Technical Information

The canvas instrumentation area displays source and output information such as:

```text
SOURCE: photo.png · 4032×3024 · RGBA · 8-bit/ch · 4.8 MB
OUTPUT: 1600×900 · 16:9 · PNG
```

Hovering the source filename reveals the source folder and provides a **COPY FOLDER PATH** action.

Only the containing folder is copied, not the filename. This makes it easy to paste the image location into another tool, File Explorer, or terminal.

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+Z` | Undo |
| `Ctrl+Y` | Redo |
| `Ctrl+D` | Duplicate selected glyph-mask layer |
| `Delete` | Delete selected glyph-mask layer |
| Arrow keys | Fine nudge active image/mask |
| `Shift` + Arrow keys | Larger nudge |
| `R` | Reset selected glyph-mask controls |
| `0` | Reset image transform |

Keyboard editing shortcuts are suppressed while typing in text, numeric, and combo-box controls.

Mask Repair has additional contextual controls documented in its section above and in the live canvas status strip.

---

## Windows Application

GoFit can be packaged as a standalone Windows desktop application using PyInstaller's **one-directory** mode.

The packaged application is located under:

```text
dist\GoFit\
```

Launch:

```text
dist\GoFit\GoFit.exe
```

The entire `dist\GoFit\` directory is the application package. Do not copy or distribute only `GoFit.exe`; the executable depends on the accompanying `_internal` files, including the packaged Python runtime.

The `build\` directory contains PyInstaller intermediate files and is **not** the distributable application.

Python does not need to be separately installed on the target Windows machine when using the packaged build.

---

## Run from Source

Python 3.11 is the current GoFit development/build environment.

```powershell
cd "PATH\TO\GoFit"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

A minimal `requirements.txt` for the current application is:

```text
Pillow>=12.0,<14
rembg[cpu]
```

---

## Building GoFit

A separate `.buildenv` virtual environment can keep packaging dependencies isolated from the normal development environment.

### Create the Build Environment

```powershell
py -3.11 -m venv .buildenv
.\.buildenv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller
```

Verify the active environment:

```powershell
python --version
python -c "import sys; print(sys.executable)"
python -c "import rembg, onnxruntime; print('Dependencies OK')"
```

### Build the Windows Application

From the GoFit project root with `.buildenv` active:

```powershell
python -m PyInstaller --noconfirm --clean --windowed --onedir --name GoFit --icon GoFit.ico --add-data "GoFit.png:." --add-data "GoFit.ico:." --collect-all rembg --collect-all onnxruntime app.py
```

The finished application is created under:

```text
dist\GoFit\
```

The `GoFit.png` and `GoFit.ico` assets are explicitly included so the application, Help Center, startup interface, and Windows executable can use the project artwork.

---

## Application Icon

The Windows executable uses:

```text
GoFit.ico
```

The source artwork is retained as:

```text
GoFit.png
```

A multi-resolution Windows ICO can be generated from the PNG using Pillow:

```powershell
python -c "from PIL import Image; im=Image.open('GoFit.png').convert('RGBA'); im.save('GoFit.ico', format='ICO', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
```

The artwork's frame-breaking robot became an appropriate visual metaphor for GoFit: an image pushing beyond its original rectangle.

---

## Project Identity

GoFit belongs to a family of experimental utilities using permanent project/catalog numbers.

```text
PROTOTYPE 0003 = GoFit
BUILD 1.6.6    = current software revision
```

The word **PROTOTYPE** describes the project family rather than software maturity. GoFit can remain **PROTOTYPE 0003** regardless of how mature the application becomes.

Example catalog:

```text
PROTOTYPE 0001 // GoGrabFrame
PROTOTYPE 0003 // GoFit
PROTOTYPE 0004 // ...
```

The prototype number identifies the project. The build number identifies the software revision.

---

## UI Theme

The interface uses a restrained Japanese experimental-workstation aesthetic:

- Dark blue-black equipment surfaces
- Mint/cyan instrumentation accents
- Salmon attention highlights
- Warm yellow and restrained blue secondary accents
- Thin technical lines and separators
- Compact controls
- Monospaced technical typography
- English-first functional controls
- Japanese engineering-style annotations for identity and atmosphere
- Collapsible subsystems and instrument rails
- Useful technical metadata rather than decorative pseudo-data

The interface is intentionally **not** generic cyberpunk, vaporwave, or a fully bilingual UI. Retro styling should add character without making the application harder to use.

The design language treats GoFit less like a conventional graphics application and more like a piece of imaginary specialist equipment: compact, functional, slightly playful, and visually identifiable.

See `PROTOTYPE UI Theme README.md` for the broader design language shared by the PROTOTYPE project family.

---

## Repository Structure

A typical active project root looks like:

```text
GoFit/
├── app.py
├── GoFit.ico
├── GoFit.png
├── GoFit.spec
├── requirements.txt
├── README.md
├── PROTOTYPE UI Theme README.md
└── _archive/
```

Development and generated directories may also exist locally:

```text
.buildenv/
.venv/
build/
dist/
__pycache__/
```

---

## Source Control

Recommended `.gitignore` entries:

```gitignore
# Virtual environments
.buildenv/
.venv/

# Python cache
__pycache__/
*.pyc

# PyInstaller output
build/
dist/

# Local development archive
_archive/
```

`GoFit.spec`, `GoFit.png`, and `GoFit.ico` can remain under source control as project/build assets.

Historical upgrade scripts, version-specific READMEs, and backup application files can be moved into `_archive` once a build is consolidated.

Going forward, the preferred approach is to maintain a clean consolidated `app.py` while source control preserves implementation history.

---

## Development Philosophy

GoFit is deliberately not intended to become a replacement for a full graphics editor.

The project favors:

- Fast visual experimentation
- Direct manipulation
- Small specialized tools
- Unusual but useful composition methods
- Local processing where practical
- User-visible control over large local AI assets
- Progressive disclosure instead of permanent interface clutter
- Technical information when that information is genuinely useful
- Context-sensitive controls and guidance
- A recognizable visual identity without sacrificing usability

Features should earn their place in the interface. Complexity can exist underneath the application without requiring the user to interact with all of it at once.

---

## Current Status

**PROTOTYPE 0003 // BUILD 1.6.6**

GoFit has progressed from its original glyph-mask experiment into a functional Windows image-composition utility with direct manipulation, reusable glyph masks, editable mask layers, local AI subject isolation, repairable segmentation masks, precision mask navigation, model-storage management, contextual guidance, application artwork, and Windows packaging.

The current development phase continues to emphasize workflow refinement, reliability, performance, packaging, and expanding GoFit's creative capabilities without losing the compact nature of the original tool.

> **PROTOTYPE 0003 // GoFit**  
> **Fit the image. Break the rectangle.**
