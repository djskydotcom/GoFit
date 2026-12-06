# GoFit // ゴーフィット

**PROTOTYPE 0003 // 試作計画 0003**  
**DEVELOPMENT / ADJUSTMENT PHASE // 開発・調整工程**  
**BUILD 1.3.9**

GoFit is a compact Windows image-composition utility for quickly fitting, positioning, masking, isolating, and exporting images for common social-media and entertainment aspect ratios.

The project started as a deliberately small glyph-mask proof of concept. It has grown into a lightweight visual compositor while keeping the original idea intact: make unusual image layouts quickly without turning the application into a full graphics editor.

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

---

## Direct Canvas Controls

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

The goal is to keep the canvas itself central to the workflow rather than requiring every adjustment to be made through sliders or numeric fields.

---

## Glyph Masks

One of GoFit's original ideas is the ability to treat font glyphs as reusable visual shapes rather than simply as text.

- Load a TTF or OTF font.
- Use a glyph as an image visibility mask.
- Scale, position, rotate, stretch, and invert the glyph.
- Add borders around glyph masks.
- Inspect mask outlines, bounds, and debug views.
- Generate automatic mask copies using row, column, and grid layouts.
- Apply spacing, scale steps, and rotation steps to generated copies.
- Convert generated copies into independently editable mask layers.

This makes symbol fonts, geometric fonts, dingbats, unusual characters, and other font-based shapes useful as compositional elements.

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
- Combined into the composition

Generated mask-copy patterns can be converted into individual mask layers so every resulting glyph can be positioned, resized, rotated, renamed, hidden, reordered, duplicated, or deleted independently.

The Mask Layers panel can collapse into a narrow vertical instrument rail when layer editing is not needed.

---

## Subject Isolation

GoFit includes local AI-assisted subject isolation using **rembg** and **ONNX Runtime**.

This provides a local background-removal workflow that can be incorporated into image compositions without depending on an external image-processing service.

The feature is intentionally integrated as another composition tool rather than turning GoFit into a dedicated background-removal application.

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

The interface is designed around the idea of a compact visual workstation: controls are available when needed but can move out of the way when attention returns to the image.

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
| `Ctrl+D` | Duplicate selected mask layer |
| `Delete` | Delete selected mask layer |
| Arrow keys | Fine nudge active image/mask |
| `Shift` + Arrow keys | Larger nudge |
| `R` | Reset selected mask controls |
| `0` | Reset image transform |

Keyboard editing shortcuts are suppressed while typing in text, numeric, and combo-box controls.

---

## Windows Application

GoFit can be packaged as a standalone Windows desktop application.

The packaged application is located under:

```text
dist\GoFit\
```

and launched with:

```text
GoFit.exe
```

GoFit currently uses PyInstaller's **one-directory** packaging mode.

Because the executable depends on files packaged alongside it, distribute or move the entire:

```text
dist\GoFit\
```

directory rather than copying `GoFit.exe` by itself.

Python is not required on the target Windows machine when using the packaged build.

---

## Run from Source

GoFit can also be run directly from Python.

Python 3.11 is the current development/build environment.

From PowerShell:

```powershell
cd "PATH\TO\GoFit"

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python app.py
```

For an existing environment:

```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```

---

## Building GoFit

A separate `.buildenv` virtual environment can be used to keep packaging dependencies isolated from the normal development environment.

### Create the Build Environment

```powershell
py -3.11 -m venv .buildenv
.\.buildenv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install the CPU version of rembg and its ONNX Runtime backend:

```powershell
python -m pip install "rembg[cpu]"
```

Install PyInstaller:

```powershell
python -m pip install pyinstaller
```

If additional GoFit dependencies are maintained in `requirements.txt`, install those into the build environment as well:

```powershell
python -m pip install -r requirements.txt
```

### Verify the Build Environment

Check the active Python interpreter:

```powershell
python --version
python -c "import sys; print(sys.executable)"
```

Verify the image-isolation dependencies:

```powershell
python -c "import rembg, onnxruntime; print('Dependencies OK')"
```

---

## Build the Windows Application

From the GoFit project root with `.buildenv` active:

```powershell
python -m PyInstaller --noconfirm --clean --windowed --onedir --name GoFit --icon GoFit.ico --collect-all rembg --collect-all onnxruntime app.py
```

A successful build produces:

```text
dist\
└── GoFit\
    ├── GoFit.exe
    └── ...
```

The entire `GoFit` directory is the distributable application.

PyInstaller also creates temporary/intermediate build data under:

```text
build\
```

Neither `build` nor `dist` needs to be committed to source control.

---

## Application Icon

The Windows executable uses:

```text
GoFit.ico
```

A multi-resolution Windows ICO can be generated from `GoFit.png` using Pillow:

```powershell
python -c "from PIL import Image; im=Image.open('GoFit.png').convert('RGBA'); im.save('GoFit.ico', format='ICO', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
```

The resulting ICO contains multiple standard Windows icon sizes for use by the executable and Windows shell.

---

## Project Identity

GoFit belongs to a family of experimental utilities using permanent project/catalog numbers.

```text
PROTOTYPE 0003 = GoFit
BUILD 1.3.9    = current software revision
```

The word **PROTOTYPE** describes the project family rather than software maturity.

GoFit can remain:

```text
PROTOTYPE 0003
```

regardless of how mature the application becomes.

Earlier and future tools can use the same catalog system, for example:

```text
PROTOTYPE 0001 // GoGrabFrame
PROTOTYPE 0003 // GoFit
PROTOTYPE 0004 // ...
```

The prototype number identifies the project.

The build number identifies the software revision.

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

The interface is intentionally **not** generic cyberpunk, vaporwave, or a fully bilingual UI.

Retro styling should add character without making the application harder to use.

The design language treats GoFit less like a conventional graphics application and more like a piece of imaginary specialist equipment: compact, functional, slightly playful, and visually identifiable.

See:

```text
PROTOTYPE UI Theme README.md
```

for the broader design language shared by the PROTOTYPE project family.

---

## Repository Structure

The active repository is intentionally kept relatively small.

A typical project root looks like:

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

These are not part of the core source tree.

---

## Source Control

Generated build output, Python virtual environments, caches, and local archives should remain outside source control.

Recommended `.gitignore` entries:

```gitignore
# Build environment
.buildenv/

# Development environment
.venv/

# Python
__pycache__/
*.pyc

# PyInstaller
build/
dist/

# Local development archive
_archive/
```

`GoFit.spec` can remain in source control so the PyInstaller configuration can evolve with the application.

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
- Progressive disclosure instead of permanent interface clutter
- Technical information when that information is genuinely useful
- A recognizable visual identity without sacrificing usability

Features should earn their place in the interface.

Complexity can exist underneath the application without requiring the user to interact with all of it at once.

---

## Current Status

**PROTOTYPE 0003 // BUILD 1.3.9**

GoFit has progressed from its original glyph-mask experiment into a functional Windows image-composition utility.

The original experiment has been proven: arbitrary font glyphs work well as reusable image masks. The project has since expanded into image transforms, generated mask patterns, editable mask layers, direct canvas manipulation, local subject isolation, technical instrumentation, Windows application packaging, and a reusable PROTOTYPE-family interface language.

The current development phase focuses on workflow refinement, reliability, packaging, and continuing to expand GoFit's creative capabilities without losing the compact nature of the original tool.

> **PROTOTYPE 0003 // GoFit**  
> **Fit the image. Break the rectangle.**