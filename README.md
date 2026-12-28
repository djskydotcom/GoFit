# GoFit // ゴーフィット

**PROTOTYPE 0003 // 試作計画 0003**  
**DEVELOPMENT / ADJUSTMENT PHASE // 開発・調整工程**  
**BUILD 1.7**

GoFit is a compact Windows image-composition utility for quickly fitting, positioning, masking, isolating, repairing, and exporting images for common social-media and entertainment aspect ratios.

The project began as a deliberately small glyph-mask proof of concept. It has grown into a lightweight visual compositor while keeping the original idea intact: make unusual image layouts quickly without turning the application into a full graphics editor.

> **Modern function inside an imaginary Japanese prototype workstation.**
>
> **Fit the image. Break the rectangle.**

---

## Current Capabilities

### Image and Canvas

- Open an image and place it on a target canvas.
- Save and reopen editable GoFit project files with linked source/background images and repaired AI masks.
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

The bottom status bar includes a **SHORTCUTS** menu that opens a complete list of canvas, history,
mask, and mask-repair shortcuts.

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

GoFit can be packaged as a standalone portable Windows desktop application using PyInstaller's **one-file** mode.

The finished distributable is:

```text
dist\GoFit.exe
```

`GoFit.exe` contains the GoFit application, packaged Python runtime, application artwork, and the dependencies required by the build. Python does not need to be separately installed on the target Windows machine.

The optional AI segmentation model files are intentionally **not** bundled inside `GoFit.exe`. When Subject Isolation requires a model that is not already present, the model is stored separately in the user's local rembg model directory. GoFit's **? HELP → AI MODEL STORAGE** panel can inspect and remove those downloaded models.

The `build\` directory contains PyInstaller intermediate files and is **not** part of the distributable application.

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

## Automated Tests

GoFit's standard-library unittest suite validates project serialization, mask-copy layouts,
Pillow composition helpers, and perspective solving without requiring a visible GUI.

```powershell
python -m unittest discover -s tests -v
```

A minimal `requirements.txt` for the current application is:

```text
Pillow>=12.0,<14
rembg[cpu]
```

## Building GoFit

Build GoFit with the same Python environment that contains the optional rembg and ONNX Runtime dependencies. Using `python -m PyInstaller` helps ensure the build is performed by that same Python interpreter.

Before building, verify the active environment:

```powershell
python --version
python -c "import sys; print(sys.executable)"
python -c "import rembg, onnxruntime; print('rembg:', rembg.__file__); print('onnxruntime:', onnxruntime.__version__)"
python -m PyInstaller --version
```

### Recommended Windows One-File Build

From the GoFit project root:

```powershell
python -m PyInstaller --noconfirm --clean --windowed --onefile --name GoFit --icon GoFit.ico --add-data "GoFit.png;." --collect-all rembg --collect-all onnxruntime --collect-all pymatting --hidden-import rembg --hidden-import rembg.bg --hidden-import rembg.sessions --hidden-import onnxruntime app.py
```

This is the recommended build command for the current application. The explicit rembg, ONNX Runtime, and pymatting collection options are included because Subject Isolation depends on components that may not be discovered reliably by a basic PyInstaller build.

The completed portable application is created as:

```text
dist\GoFit.exe
```

Only `GoFit.exe` is required for the core portable application. AI model files remain external and are managed separately through rembg/GoFit model storage.

The `GoFit.png` asset is explicitly included for the application, Help Center, and startup artwork. `GoFit.ico` is supplied to PyInstaller as the Windows executable icon.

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
BUILD 1.7      = current software revision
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

**PROTOTYPE 0003 // BUILD 1.7**

GoFit has progressed from its original glyph-mask experiment into a functional Windows image-composition utility with direct manipulation, reusable glyph masks, editable mask layers, local AI subject isolation, repairable segmentation masks, precision mask navigation, model-storage management, contextual guidance, application artwork, and Windows packaging.

The current development phase continues to emphasize workflow refinement, reliability, performance, packaging, and expanding GoFit's creative capabilities without losing the compact nature of the original tool.

> **PROTOTYPE 0003 // GoFit**  
> **Fit the image. Break the rectangle.**
