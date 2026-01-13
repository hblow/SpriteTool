#!/usr/bin/env python3
"""
Sprite Tool - A command line tool for cutting and combining sprite sheets.

This tool provides functionality to:
- Cut sprite sheets into individual sprite images
- Combine individual sprites into a single sprite sheet
- Remove background colors from images

The tool features a TUI (Text User Interface) with arrow key navigation.
"""

import os
import re
import sys
from pathlib import Path
from typing import Optional, Tuple, List, Set, Dict, Any, Callable

from PIL import Image

# Try to import readchar for TUI navigation, fall back to simple input if not available
try:
    import readchar
    TUI_AVAILABLE = True
except ImportError:
    TUI_AVAILABLE = False


class UserReturn(Exception):
    """
    Exception raised when user wants to return to main menu.

    This exception is caught by the main menu loop to gracefully
    return the user to the main menu from any sub-operation.
    """
    pass


class UserQuit(Exception):
    """
    Exception raised when user wants to quit the application.

    This exception is caught at the top level to cleanly exit
    the application from any point.
    """
    pass


def clear_screen() -> None:
    """
    Clear the terminal screen.

    Uses 'cls' command on Windows and 'clear' on Unix-like systems.

    Returns:
        None
    """
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header() -> None:
    """
    Print the application header/banner.

    Displays a formatted header with the application name.

    Returns:
        None
    """
    print("=" * 50)
    print("           SPRITE TOOL")
    print("=" * 50)
    print()


def print_navigation_hint() -> None:
    """
    Print hint about navigation commands for text input mode.

    Displays instructions for using 'back' and 'quit' commands.

    Returns:
        None
    """
    print("(Type 'back' to return to menu, 'quit' to exit)\n")


def tui_select_menu(title: str, options: List[str], allow_back: bool = True) -> Optional[int]:
    """
    Display a TUI menu with arrow key navigation.

    Presents a list of options that the user can navigate using arrow keys
    and select with Enter. Supports 'q' to quit.

    Parameters:
        title: The title to display above the menu options.
        options: A list of option strings to display.
        allow_back: If True, allows user to type 'back' to return None.
                   Currently unused for TUI mode but kept for API consistency.

    Returns:
        The index of the selected option (0-based).

    Raises:
        UserQuit: If user presses 'q' to quit the application.
    """
    if not TUI_AVAILABLE:
        # Fallback to simple numbered input
        return _fallback_select_menu(title, options, allow_back)

    selected = 0

    while True:
        clear_screen()
        print_header()
        print(title)
        print()

        # Display options with selection indicator
        for i, option in enumerate(options):
            if i == selected:
                print(f"  > {option} <")
            else:
                print(f"    {option}")

        print()
        print("Navigation: ↑/↓ arrows to move, Enter to select, Q to quit")

        # Read key
        key = readchar.readkey()

        if key == readchar.key.UP:
            selected = (selected - 1) % len(options)
        elif key == readchar.key.DOWN:
            selected = (selected + 1) % len(options)
        elif key == readchar.key.ENTER or key == '\r' or key == '\n':
            return selected
        elif key.lower() == 'q':
            raise UserQuit()


def _fallback_select_menu(title: str, options: List[str], allow_back: bool = True) -> Optional[int]:
    """
    Fallback menu selection using numbered input when TUI is not available.

    Parameters:
        title: The title to display above the menu options.
        options: A list of option strings to display.
        allow_back: If True, allows user to type 'back' to return None.

    Returns:
        The index of the selected option (0-based), or None if user typed 'back'.

    Raises:
        UserQuit: If user types 'quit' to exit the application.
    """
    clear_screen()
    print_header()
    print(title)
    print()

    for i, option in enumerate(options):
        print(f"  {i + 1}. {option}")

    print()
    if allow_back:
        print("(Type 'back' to return, 'quit' to exit)")
    else:
        print("(Type 'quit' to exit)")
    print()

    while True:
        choice = input(f"Enter choice (1-{len(options)}): ").strip().lower()

        if choice == 'quit':
            raise UserQuit()
        if choice == 'back' and allow_back:
            raise UserReturn()

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(options):
                return idx
        except ValueError:
            pass

        print(f"Please enter a number between 1 and {len(options)}")


def get_input_with_navigation(prompt: str) -> str:
    """
    Get text input from user with support for navigation commands.

    Reads a line of input and checks for special navigation commands.
    Supports 'back' to return to menu and 'quit' to exit application.

    Parameters:
        prompt: The prompt string to display before input.

    Returns:
        The user's input string (stripped of whitespace).

    Raises:
        UserReturn: If user types 'back'.
        UserQuit: If user types 'quit'.
    """
    value = input(prompt).strip()
    if value.lower() == 'back':
        raise UserReturn()
    if value.lower() == 'quit':
        raise UserQuit()
    return value


def get_valid_int(prompt: str, min_val: Optional[int] = None, max_val: Optional[int] = None) -> int:
    """
    Get a valid integer input from the user with optional range validation.

    Continuously prompts the user until a valid integer within the
    specified range is provided. Supports navigation commands.

    Parameters:
        prompt: The prompt string to display before input.
        min_val: Optional minimum allowed value (inclusive).
                If None, no minimum is enforced.
        max_val: Optional maximum allowed value (inclusive).
                If None, no maximum is enforced.

    Returns:
        A valid integer within the specified range.

    Raises:
        UserReturn: If user types 'back' or presses Escape.
        UserQuit: If user types 'quit'.
    """
    while True:
        try:
            value_str = get_input_with_navigation(prompt)
            value = int(value_str)
            if min_val is not None and value < min_val:
                print(f"Value must be at least {min_val}")
                continue
            if max_val is not None and value > max_val:
                print(f"Value must be at most {max_val}")
                continue
            return value
        except ValueError:
            print("Please enter a valid integer.")


def parse_color(color_str: str) -> Optional[Tuple[int, int, int]]:
    """
    Parse a color string in RGB or hex format.

    Accepts multiple color formats and converts them to an RGB tuple.

    Parameters:
        color_str: A string representing a color in one of these formats:
                  - Hex with hash: "#RRGGBB" (e.g., "#FF00FF")
                  - Hex without hash: "RRGGBB" (e.g., "FF00FF")
                  - RGB comma-separated: "R,G,B" (e.g., "255,0,255")
                  - RGB with spaces: "R, G, B" (e.g., "255, 0, 255")

    Returns:
        A tuple of (R, G, B) integers (0-255 each), or None if the
        input string is not a valid color format.

    Examples:
        >>> parse_color("#FF00FF")
        (255, 0, 255)
        >>> parse_color("255,0,255")
        (255, 0, 255)
        >>> parse_color("invalid")
        None
    """
    color_str = color_str.strip()

    # Try hex format
    hex_match = re.match(r'^#?([0-9A-Fa-f]{6})$', color_str)
    if hex_match:
        hex_val = hex_match.group(1)
        r = int(hex_val[0:2], 16)
        g = int(hex_val[2:4], 16)
        b = int(hex_val[4:6], 16)
        return (r, g, b)

    # Try RGB format
    rgb_match = re.match(r'^(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})$', color_str)
    if rgb_match:
        r = int(rgb_match.group(1))
        g = int(rgb_match.group(2))
        b = int(rgb_match.group(3))
        if all(0 <= v <= 255 for v in (r, g, b)):
            return (r, g, b)

    return None


def get_color_input(prompt: str) -> Optional[Tuple[int, int, int]]:
    """
    Get a valid color input from the user with validation.

    Continuously prompts the user until a valid color is provided.
    Supports both hex and RGB formats. Supports navigation commands.

    Parameters:
        prompt: The prompt string to display before input.

    Returns:
        A tuple of (R, G, B) integers (0-255 each), or None if
        the user enters an empty string.

    Raises:
        UserReturn: If user types 'back' or presses Escape.
        UserQuit: If user types 'quit'.
    """
    while True:
        color_str = get_input_with_navigation(prompt)
        if not color_str:
            return None

        color = parse_color(color_str)
        if color:
            return color
        else:
            print("Invalid color format. Use hex (#RRGGBB or RRGGBB) or RGB (R,G,B)")
            print("Example: #FF00FF or 255,0,255")


def collect_all_colors(images: List[Image.Image]) -> Set[Tuple[int, int, int]]:
    """
    Collect all unique RGB colors from a list of PIL images.

    Iterates through all pixels in all images and collects unique
    RGB color values. Only considers non-transparent pixels (alpha > 0).

    Parameters:
        images: A list of PIL Image objects to analyze.
               Images will be converted to RGBA mode if necessary.

    Returns:
        A set of unique (R, G, B) tuples representing all colors
        found in the images.

    Note:
        This function may be slow for large images or many images
        as it iterates through every pixel.
    """
    colors = set()
    for img in images:
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        pixels = img.load()
        width, height = img.size
        for y in range(height):
            for x in range(width):
                r, g, b, a = pixels[x, y]
                if a > 0:  # Only count non-transparent pixels
                    colors.add((r, g, b))
    return colors


def find_unused_color(used_colors: Set[Tuple[int, int, int]]) -> Tuple[int, int, int]:
    """
    Find an RGB color that is not present in the given set of colors.

    Attempts to find an unused color by first checking common background
    colors (magenta, cyan, etc.), then systematically searching the
    color space if necessary.

    Parameters:
        used_colors: A set of (R, G, B) tuples representing colors
                    that should be avoided.

    Returns:
        A tuple of (R, G, B) integers representing an unused color.
        Guaranteed to return a color not in used_colors unless the
        entire color space is exhausted (extremely unlikely).

    Note:
        The function prioritizes commonly-used sprite background colors
        like magenta (#FF00FF) and cyan (#00FFFF) as they are easily
        distinguishable and traditionally used in game development.
    """
    # Try some common background colors first
    candidates = [
        (255, 0, 255),    # Magenta
        (0, 255, 255),    # Cyan
        (255, 255, 0),    # Yellow
        (0, 255, 0),      # Green
        (255, 0, 0),      # Red
        (0, 0, 255),      # Blue
        (128, 0, 128),    # Purple
        (255, 128, 0),    # Orange
        (0, 128, 128),    # Teal
        (128, 128, 0),    # Olive
    ]

    for color in candidates:
        if color not in used_colors:
            return color

    # If all candidates are used, search systematically
    for r in range(0, 256, 17):
        for g in range(0, 256, 17):
            for b in range(0, 256, 17):
                if (r, g, b) not in used_colors:
                    return (r, g, b)

    # Fallback (extremely unlikely to reach)
    return (1, 1, 1)


def cut_spritesheet() -> None:
    """
    Cut a spritesheet into individual sprite images.

    Guides the user through the process of extracting individual sprites
    from a larger spritesheet image. The user specifies:
    - The source spritesheet image file
    - Starting X/Y coordinates for cutting
    - Width and height of each sprite
    - Number of columns and rows to extract
    - Output naming convention

    The extracted sprites are saved as PNG files with sequential naming
    (e.g., "player_00.png", "player_01.png", etc.) in a subdirectory
    of the output folder.

    Returns:
        None

    Raises:
        UserReturn: If user requests to return to main menu.
        UserQuit: If user requests to quit the application.

    Side Effects:
        - Creates output directory if it doesn't exist
        - Saves extracted sprite images to disk
        - Prints progress and result information to stdout
    """
    print("\n--- CUT SPRITESHEET ---\n")
    print_navigation_hint()

    # Get input file path
    while True:
        filepath = get_input_with_navigation("Enter the path to the spritesheet image: ")
        if not filepath:
            print("Please enter a valid path.")
            continue

        filepath = Path(filepath)
        if not filepath.exists():
            print(f"File not found: {filepath}")
            continue
        if not filepath.is_file():
            print("Please enter a path to a file, not a directory.")
            continue
        break

    # Load the image
    try:
        img = Image.open(filepath)
        print(f"Image loaded: {img.width}x{img.height} pixels")
    except Exception as e:
        print(f"Error loading image: {e}")
        return

    # Get starting coordinates
    print("\nEnter the starting coordinates for cutting:")
    start_x = get_valid_int("  Start X coordinate: ", min_val=0, max_val=img.width - 1)
    start_y = get_valid_int("  Start Y coordinate: ", min_val=0, max_val=img.height - 1)

    # Get sprite dimensions
    print("\nEnter the dimensions of each sprite:")
    sprite_width = get_valid_int("  Sprite width (pixels): ", min_val=1, max_val=img.width - start_x)
    sprite_height = get_valid_int("  Sprite height (pixels): ", min_val=1, max_val=img.height - start_y)

    # Calculate how many sprites can fit
    max_cols = (img.width - start_x) // sprite_width
    max_rows = (img.height - start_y) // sprite_height

    print(f"\nMaximum sprites that can be extracted: {max_cols} columns x {max_rows} rows = {max_cols * max_rows} sprites")

    # Get number of columns and rows to extract
    num_cols = get_valid_int(f"  Number of columns to extract (1-{max_cols}): ", min_val=1, max_val=max_cols)
    num_rows = get_valid_int(f"  Number of rows to extract (1-{max_rows}): ", min_val=1, max_val=max_rows)

    # Get output name
    output_name = get_input_with_navigation("\nEnter the output name for sprites (e.g., 'player'): ")
    if not output_name:
        output_name = "sprite"

    # Create output directory
    output_dir = Path("output") / output_name
    output_dir.mkdir(parents=True, exist_ok=True)

    # Cut and save sprites
    sprite_count = 0
    for row in range(num_rows):
        for col in range(num_cols):
            x = start_x + (col * sprite_width)
            y = start_y + (row * sprite_height)

            # Crop the sprite
            sprite = img.crop((x, y, x + sprite_width, y + sprite_height))

            # Save with naming convention
            output_path = output_dir / f"{output_name}_{sprite_count:02d}.png"
            sprite.save(output_path, "PNG")
            sprite_count += 1

    print(f"\nSuccessfully extracted {sprite_count} sprites to: {output_dir.absolute()}")
    input("\nPress Enter to continue...")


def combine_sprites() -> None:
    """
    Combine individual sprite images into a single spritesheet.

    Guides the user through the process of combining multiple animation
    folders into a single spritesheet. Each animation folder should contain
    sprites of the same dimensions. The function:

    - Validates that all sprites within each folder have identical dimensions
    - Groups animations by sprite size to avoid dead space
    - Places each animation on its own row
    - Automatically selects a background color not used in any sprite
    - Outputs a single PNG spritesheet

    Expected folder structure:
        input_folder/
        ├── Animation1/
        │   ├── frame_01.png
        │   ├── frame_02.png
        │   └── ...
        ├── Animation2/
        │   └── ...
        └── ...

    Returns:
        None

    Raises:
        UserReturn: If user requests to return to main menu.
        UserQuit: If user requests to quit the application.

    Side Effects:
        - Creates output directory if it doesn't exist
        - Saves combined spritesheet to disk
        - Prints progress and result information to stdout

    Note:
        If sprites within a folder have mismatched dimensions, an error
        is displayed and the operation is aborted.
    """
    print("\n--- COMBINE SPRITES ---\n")
    print_navigation_hint()

    # Get input folder path
    while True:
        folder_path = get_input_with_navigation("Enter the path to the folder containing animation folders: ")
        if not folder_path:
            print("Please enter a valid path.")
            continue

        folder_path = Path(folder_path)
        if not folder_path.exists():
            print(f"Folder not found: {folder_path}")
            continue
        if not folder_path.is_dir():
            print("Please enter a path to a directory.")
            continue
        break

    # Find all animation folders
    animation_folders = [f for f in folder_path.iterdir() if f.is_dir()]

    if not animation_folders:
        print("No animation folders found in the specified directory.")
        input("\nPress Enter to continue...")
        return

    animation_folders.sort()
    print(f"\nFound {len(animation_folders)} animation folder(s):")
    for folder in animation_folders:
        print(f"  - {folder.name}")

    # Collect all images from all folders and validate dimensions within each folder
    all_animations: List[Dict[str, Any]] = []
    all_images_flat: List[Image.Image] = []  # For color collection
    has_errors = False

    for anim_folder in animation_folders:
        # Get all image files in the folder
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp'}
        images = [f for f in anim_folder.iterdir()
                  if f.is_file() and f.suffix.lower() in image_extensions]
        images.sort()

        if not images:
            print(f"  Warning: No images found in {anim_folder.name}")
            continue

        # Load images and validate all have the same dimensions
        loaded_images: List[Dict[str, Any]] = []
        first_size: Optional[Tuple[int, int]] = None
        size_mismatch = False
        mismatched_files: List[Tuple[str, Tuple[int, int]]] = []

        for img_path in images:
            try:
                img = Image.open(img_path)
                # Convert to RGBA if necessary
                if img.mode != 'RGBA':
                    img = img.convert('RGBA')

                current_size = (img.width, img.height)

                if first_size is None:
                    first_size = current_size
                elif current_size != first_size:
                    size_mismatch = True
                    mismatched_files.append((img_path.name, current_size))

                loaded_images.append({
                    'image': img,
                    'path': img_path,
                    'size': current_size
                })
                all_images_flat.append(img)
            except Exception as e:
                print(f"  Warning: Could not load {img_path.name}: {e}")

        if size_mismatch:
            print(f"\n  ERROR: Size mismatch in folder '{anim_folder.name}'!")
            print(f"    Expected size: {first_size[0]}x{first_size[1]} (from first image)")
            print(f"    Mismatched files:")
            for filename, size in mismatched_files:
                print(f"      - {filename}: {size[0]}x{size[1]}")
            has_errors = True
            continue

        if loaded_images:
            all_animations.append({
                'name': anim_folder.name,
                'images': [item['image'] for item in loaded_images],
                'size': first_size
            })

    if has_errors:
        print("\n" + "=" * 50)
        print("ERROR: Cannot proceed due to size mismatches within animation folders.")
        print("Please ensure all images within each folder have the same dimensions.")
        print("=" * 50)
        input("\nPress Enter to continue...")
        return

    if not all_animations:
        print("No valid images found to combine.")
        input("\nPress Enter to continue...")
        return

    # Group animations by size
    size_groups: Dict[Tuple[int, int], List[Dict[str, Any]]] = {}
    for anim in all_animations:
        size = anim['size']
        if size not in size_groups:
            size_groups[size] = []
        size_groups[size].append(anim)

    print(f"\nFound {len(size_groups)} different sprite size(s):")
    for size, anims in size_groups.items():
        anim_names = ', '.join(a['name'] for a in anims)
        total_frames = sum(len(a['images']) for a in anims)
        print(f"  {size[0]}x{size[1]}: {len(anims)} animation(s) ({total_frames} frames) - {anim_names}")

    # Each animation gets its own row
    # Calculate max frames per size group to determine width
    total_frames = sum(len(anim['images']) for anim in all_animations)
    print(f"\nTotal frames to combine: {total_frames}")
    print("\nEach animation will be placed on its own row.")

    # Find unused background color
    print("\nAnalyzing sprite colors to find unused background color...")
    used_colors = collect_all_colors(all_images_flat)
    bg_color = find_unused_color(used_colors)
    bg_color_hex = "#{:02X}{:02X}{:02X}".format(bg_color[0], bg_color[1], bg_color[2])
    print(f"Background color selected: RGB({bg_color[0]}, {bg_color[1]}, {bg_color[2]}) / {bg_color_hex}")

    # Calculate spritesheet dimensions
    # Each size group is placed separately
    # Each animation within a group gets its own row
    # Width is determined by the max frames in any animation within that size group
    size_group_layouts: List[Dict[str, Any]] = []
    total_height = 0
    max_width = 0

    for size, anims in size_groups.items():
        sprite_width, sprite_height = size

        # Find max frames in this size group (determines columns for this group)
        max_frames_in_group = max(len(a['images']) for a in anims)
        group_width = max_frames_in_group * sprite_width
        max_width = max(max_width, group_width)

        # Each animation gets one row
        group_rows = len(anims)
        group_height = group_rows * sprite_height

        size_group_layouts.append({
            'size': size,
            'anims': anims,
            'width': group_width,
            'height': group_height,
            'y_offset': total_height,
            'max_frames': max_frames_in_group
        })

        total_height += group_height

    sheet_width = max_width
    sheet_height = total_height

    print(f"\nSpritesheet dimensions: {sheet_width}x{sheet_height}")

    # Create the spritesheet with the unused background color
    spritesheet = Image.new('RGBA', (sheet_width, sheet_height), (bg_color[0], bg_color[1], bg_color[2], 255))

    # Place each size group
    for group in size_group_layouts:
        sprite_width, sprite_height = group['size']
        y_base = group['y_offset']

        for row_idx, anim in enumerate(group['anims']):
            for col, img in enumerate(anim['images']):
                x = col * sprite_width
                y = y_base + row_idx * sprite_height

                spritesheet.paste(img, (x, y), img)

    # Get output name
    output_name = get_input_with_navigation("\nEnter the output filename (without extension): ")
    if not output_name:
        output_name = "spritesheet"

    # Create output directory and save
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"{output_name}.png"
    spritesheet.save(output_path, "PNG")

    print(f"\nSuccessfully created spritesheet: {output_path.absolute()}")
    print(f"Dimensions: {sheet_width}x{sheet_height}")
    print(f"Background color: RGB({bg_color[0]}, {bg_color[1]}, {bg_color[2]}) / {bg_color_hex}")
    print(f"\nContains {len(all_animations)} animation(s) in {len(size_groups)} size group(s):")
    for group in size_group_layouts:
        size = group['size']
        print(f"\n  Size {size[0]}x{size[1]}:")
        for anim in group['anims']:
            print(f"    - {anim['name']}: {len(anim['images'])} frame(s)")

    input("\nPress Enter to continue...")


def remove_background_color() -> None:
    """
    Remove a specific background color from one or more images.

    Guides the user through the process of removing a specific color
    from images, making those pixels transparent. Supports:

    - Processing a single image file
    - Batch processing all images in a folder
    - Color specification in hex (#RRGGBB) or RGB (R,G,B) format
    - Adjustable tolerance for color matching

    The tolerance parameter allows for slight color variations to be
    matched, which is useful for images with compression artifacts
    or anti-aliasing.

    Returns:
        None

    Raises:
        UserReturn: If user requests to return to main menu.
        UserQuit: If user requests to quit the application.

    Side Effects:
        - Creates output directory if it doesn't exist
        - Saves processed images to disk as PNG files
        - Prints progress and result information to stdout
    """
    print("\n--- REMOVE BACKGROUND COLOR ---\n")
    print_navigation_hint()

    # Ask if processing single file or folder using TUI menu
    mode_idx = tui_select_menu(
        "Process a single image or a folder of images?",
        ["Single image", "Folder of images"]
    )

    mode = '1' if mode_idx == 0 else '2'

    # Get file(s) to process
    if mode == '1':
        # Single file
        print("\n")
        print_navigation_hint()
        while True:
            filepath = get_input_with_navigation("Enter the path to the image: ")
            if not filepath:
                print("Please enter a valid path.")
                continue

            filepath = Path(filepath)
            if not filepath.exists():
                print(f"File not found: {filepath}")
                continue
            if not filepath.is_file():
                print("Please enter a path to a file, not a directory.")
                continue
            break

        files_to_process = [filepath]
        output_dir = Path("output") / "bg_removed"
    else:
        # Folder
        print("\n")
        print_navigation_hint()
        while True:
            folder_path = get_input_with_navigation("Enter the path to the folder: ")
            if not folder_path:
                print("Please enter a valid path.")
                continue

            folder_path = Path(folder_path)
            if not folder_path.exists():
                print(f"Folder not found: {folder_path}")
                continue
            if not folder_path.is_dir():
                print("Please enter a path to a directory.")
                continue
            break

        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp'}
        files_to_process = [f for f in folder_path.iterdir()
                           if f.is_file() and f.suffix.lower() in image_extensions]
        files_to_process.sort()

        if not files_to_process:
            print("No image files found in the folder.")
            input("\nPress Enter to continue...")
            return

        print(f"\nFound {len(files_to_process)} image(s) to process.")
        output_dir = Path("output") / "bg_removed" / folder_path.name

    # Get color to remove
    print("\nEnter the background color to remove.")
    print("Formats accepted:")
    print("  - Hex: #RRGGBB or RRGGBB (e.g., #FF00FF or FF00FF)")
    print("  - RGB: R,G,B (e.g., 255,0,255)")

    while True:
        color = get_color_input("\nColor to remove: ")
        if color:
            break
        print("Please enter a valid color.")

    print(f"\nWill remove color: RGB({color[0]}, {color[1]}, {color[2]})")

    # Get tolerance
    print("\nEnter color tolerance (0 = exact match, higher = more lenient).")
    tolerance = get_valid_int("Tolerance (0-255, recommended 0-30): ", min_val=0, max_val=255)

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Process each file
    processed_count = 0
    for filepath in files_to_process:
        try:
            img = Image.open(filepath)

            # Convert to RGBA
            if img.mode != 'RGBA':
                img = img.convert('RGBA')

            # Get pixel data
            pixels = img.load()
            width, height = img.size

            # Remove background color
            for y in range(height):
                for x in range(width):
                    r, g, b, a = pixels[x, y]

                    # Check if pixel matches the target color within tolerance
                    if (abs(r - color[0]) <= tolerance and
                        abs(g - color[1]) <= tolerance and
                        abs(b - color[2]) <= tolerance):
                        # Make pixel transparent
                        pixels[x, y] = (r, g, b, 0)

            # Save the processed image
            output_path = output_dir / f"{filepath.stem}.png"
            img.save(output_path, "PNG")
            processed_count += 1
            print(f"  Processed: {filepath.name}")

        except Exception as e:
            print(f"  Error processing {filepath.name}: {e}")

    print(f"\nSuccessfully processed {processed_count} image(s).")
    print(f"Output saved to: {output_dir.absolute()}")
    input("\nPress Enter to continue...")


def main_menu() -> None:
    """
    Display the main menu and handle user navigation.

    Presents a TUI menu with arrow key navigation for selecting
    the main operations. Handles all user input and dispatches
    to the appropriate function based on selection.

    The menu loops continuously until the user selects Quit or
    presses 'q' to exit the application.

    Returns:
        None

    Side Effects:
        - Clears the terminal screen
        - Calls sub-functions based on user selection
        - Exits the application when user chooses to quit
    """
    menu_options = [
        "Cut a spritesheet into individual sprites",
        "Combine sprites into a spritesheet",
        "Remove background color from image(s)",
        "Quit"
    ]

    while True:
        try:
            choice = tui_select_menu(
                "What would you like to do?",
                menu_options,
                allow_back=False  # Can't go back from main menu
            )

            if choice == 0:
                cut_spritesheet()
            elif choice == 1:
                combine_sprites()
            elif choice == 2:
                remove_background_color()
            elif choice == 3:
                print("\nGoodbye!")
                sys.exit(0)

        except UserReturn:
            # User pressed Escape or typed 'back', just continue the loop
            continue
        except UserQuit:
            # User pressed 'q' or typed 'quit', exit application
            print("\nGoodbye!")
            sys.exit(0)


def main() -> None:
    """
    Main entry point for the Sprite Tool application.

    Initializes the application and starts the main menu loop.
    Handles keyboard interrupts (Ctrl+C) for clean exit.

    Returns:
        None

    Side Effects:
        - Runs the main menu loop
        - Exits the application on completion or interrupt
    """
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\nInterrupted. Goodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
