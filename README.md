# Sprite Tool

A command-line tool for cutting sprite sheets into individual sprites, combining individual sprites into sprite sheets, and removing background colors from images.

## Features

- **Cut Sprite Sheets**: Extract individual sprites from a sprite sheet with customizable starting coordinates and sprite dimensions
- **Combine Sprites**: Merge multiple animation folders into a single sprite sheet with automatic sizing and size-group organization. Each animation gets its own row for clarity.
- **Remove Background Color**: Remove specific background colors from images using RGB or hex color codes with adjustable tolerance
- **TUI Navigation**: Arrow key navigation with Enter to select, Escape to go back, and Q to quit

## Installation

### Prerequisites
- Python 3.8+
- uv (Python package manager)

### Setup

1. Navigate to the SpriteTool directory:
   ```bash
   cd SpriteTool
   ```

2. Create and activate the virtual environment:
   ```bash
   uv venv
   source .venv/bin/activate  # On Linux/Mac
   # OR
   .venv\Scripts\activate     # On Windows
   ```

3. Install dependencies:
   ```bash
   uv pip install pillow readchar
   ```

## Usage

Run the tool:
```bash
python sprite_tool.py
```

### TUI Navigation

The tool features a Text User Interface (TUI) with intuitive navigation:

**Menu Navigation:**
- **↑ / ↓ Arrow Keys** - Move selection up/down
- **Enter** - Select the highlighted option
- **Q** - Quit the application immediately

**Text Input Prompts:**
- Type **`back`** - Return to the main menu
- Type **`quit`** - Exit the application immediately
- **Ctrl+C** - Exit at any time

### Main Menu

```
==================================================
           SPRITE TOOL
==================================================

What would you like to do?

  > Cut a spritesheet into individual sprites <
    Combine sprites into a spritesheet
    Remove background color from image(s)
    Quit

Navigation: ↑/↓ arrows to move, Enter to select, Q to quit
```

---

### 1. Cutting a Sprite Sheet

1. Select option `1` from the main menu
2. Enter the path to your sprite sheet image
3. Enter the starting X and Y coordinates (where to begin cutting)
4. Enter the width and height of each individual sprite
5. Enter how many columns and rows to extract
6. Enter a name for the output files

**Output**: Individual sprites are saved to `output/<NAME>/` with naming convention:
- `NAME_00.png`
- `NAME_01.png`
- `NAME_02.png`
- etc.

**Example**:
```
--- CUT SPRITESHEET ---

(Type 'back' to return to menu, 'quit' to exit)

Enter the path to the spritesheet image: assets/character_sheet.png
Image loaded: 512x256 pixels

Enter the starting coordinates for cutting:
  Start X coordinate: 0
  Start Y coordinate: 0

Enter the dimensions of each sprite:
  Sprite width (pixels): 64
  Sprite height (pixels): 64

Maximum sprites that can be extracted: 8 columns x 4 rows = 32 sprites
  Number of columns to extract (1-8): 4
  Number of rows to extract (1-4): 2

Enter the output name for sprites (e.g., 'player'): hero

Successfully extracted 8 sprites to: /path/to/output/hero
```

---

### 2. Combining Sprites into a Sheet

1. Select option `2` from the main menu
2. Enter the path to a folder containing animation subfolders
3. Enter a name for the output file

**Input Folder Structure**:
```
my_sprites/
├── Walkcycle/
│   ├── walk_01.png
│   ├── walk_02.png
│   └── walk_03.png
├── Runcycle/
│   ├── run_01.png
│   ├── run_02.png
│   └── run_03.png
└── BasicAttack/
    ├── attack_01.png
    ├── attack_02.png
    ├── attack_03.png
    └── attack_04.png
```

**Output**: A single sprite sheet saved to `output/<NAME>.png`

#### Layout Rules:

1. **Each animation gets its own row** - No more column prompts needed. Each animation folder becomes a single row in the output.

2. **All images within a single animation folder MUST have the same dimensions.** If there's a size mismatch within a folder, the tool will display an error and list the mismatched files.

3. **Different animation folders CAN have different sprite sizes.** Animations are grouped by size and placed in separate sections of the sprite sheet.

4. **Automatic background color selection** - The tool analyzes all sprites and picks a background color that is NOT used in any of the images. This ensures the background is clearly distinguishable from the sprites. The chosen color is displayed in the terminal.

**Example**:
```
--- COMBINE SPRITES ---

(Type 'back' to return to menu, 'quit' to exit)

Enter the path to the folder containing animation folders: my_sprites

Found 3 animation folder(s):
  - BasicAttack
  - Runcycle
  - Walkcycle

Found 1 different sprite size(s):
  64x64: 3 animation(s) (10 frames) - BasicAttack, Runcycle, Walkcycle

Total frames to combine: 10

Each animation will be placed on its own row.

Analyzing sprite colors to find unused background color...
Background color selected: RGB(255, 0, 255) / #FF00FF

Spritesheet dimensions: 256x192

Enter the output filename (without extension): character_sheet

Successfully created spritesheet: /path/to/output/character_sheet.png
Dimensions: 256x192
Background color: RGB(255, 0, 255) / #FF00FF

Contains 3 animation(s) in 1 size group(s):

  Size 64x64:
    - BasicAttack: 4 frame(s)
    - Runcycle: 3 frame(s)
    - Walkcycle: 3 frame(s)
```

**Example with different-sized sprites**:
```
Found 2 different sprite size(s):
  64x64: 2 animation(s) (6 frames) - Walkcycle, Runcycle
  128x128: 1 animation(s) (4 frames) - BasicAttack

Background color selected: RGB(0, 255, 255) / #00FFFF
```

In this case, the 64x64 animations are placed first (each on their own row), then the 128x128 animations below them.

**Error Example (size mismatch within folder)**:
```
ERROR: Size mismatch in folder 'Walkcycle'!
  Expected size: 64x64 (from first image)
  Mismatched files:
    - walk_03.png: 128x128
    - walk_04.png: 96x96

ERROR: Cannot proceed due to size mismatches within animation folders.
Please ensure all images within each folder have the same dimensions.
```

---

### 3. Remove Background Color

1. Select option `3` from the main menu
2. Choose to process a single image or a folder of images
3. Enter the path to the image or folder
4. Enter the color to remove (hex or RGB format)
5. Enter a tolerance value (0 for exact match, higher for more lenient matching)

**Color Format Examples**:
- Hex: `#FF00FF` or `FF00FF`
- RGB: `255,0,255` or `255, 0, 255`

**Tolerance**: 
- `0` = Exact color match only
- `10-30` = Recommended for slight color variations
- Higher values will remove more similar colors

**Output**: Processed images are saved to `output/bg_removed/` (single file) or `output/bg_removed/<folder_name>/` (folder)

**Example**:
```
--- REMOVE BACKGROUND COLOR ---

(Type 'back' to return to menu, 'quit' to exit)

Process a single image or a folder of images?
  1. Single image
  2. Folder of images

Enter choice (1-2): 2

Enter the path to the folder: sprites/raw

Found 5 image(s) to process.

Enter the background color to remove.
Formats accepted:
  - Hex: #RRGGBB or RRGGBB (e.g., #FF00FF or FF00FF)
  - RGB: R,G,B (e.g., 255,0,255)

Color to remove: #FF00FF

Will remove color: RGB(255, 0, 255)

Enter color tolerance (0 = exact match, higher = more lenient).
Tolerance (0-255, recommended 0-30): 10

  Processed: sprite_01.png
  Processed: sprite_02.png
  Processed: sprite_03.png
  Processed: sprite_04.png
  Processed: sprite_05.png

Successfully processed 5 image(s).
Output saved to: /path/to/output/bg_removed/raw
```

---

## Supported Image Formats

- PNG (recommended for sprites with transparency)
- JPG/JPEG
- GIF
- BMP

## Output

All output files are saved to the `output/` directory in the SpriteTool folder:
- Cut sprites: `output/<sprite_name>/`
- Combined sheets: `output/<sheet_name>.png`
- Background removed: `output/bg_removed/`

## Tips

- For best results when cutting, ensure your sprite sheet has consistent sprite sizes and spacing
- When combining, organize your sprites into folders by animation type
- **Ensure all sprites in the same animation folder have identical dimensions**
- PNG format is recommended to preserve transparency
- The tool automatically handles RGBA conversion for transparency support
- When removing backgrounds, start with a low tolerance (0-10) and increase if needed
- Common background colors to remove: magenta (#FF00FF), green (#00FF00), black (#000000)
- Use `back` at any prompt to return to the main menu without completing the current operation

## License

MIT License
