#!/usr/bin/env python3
"""
Media Orientation Sorter
Sorts photos and videos into Landscape, Portrait, or Square folders based on their aspect ratio.
"""

import os
import sys
import shutil
import subprocess
import json
import threading
from pathlib import Path
from typing import Tuple, Optional, List, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

# Try to import PIL for image processing
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Supported file extensions
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp', '.heic', '.heif'}
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm', '.m4v', '.mpg', '.mpeg', '.3gp'}

# Orientation categories
LANDSCAPE = "Landscape"
PORTRAIT = "Portrait"
SQUARE = "Square"


def get_image_dimensions(file_path: Path) -> Optional[Tuple[int, int]]:
    """Get dimensions of an image file using PIL."""
    if not PIL_AVAILABLE:
        print("⚠️  Warning: Pillow not installed. Cannot process images.")
        print("   Install with: pip install Pillow")
        return None
    
    try:
        with Image.open(file_path) as img:
            return img.size  # Returns (width, height)
    except Exception as e:
        print(f"⚠️  Could not read image {file_path.name}: {e}")
        return None


def get_video_dimensions(file_path: Path) -> Optional[Tuple[int, int]]:
    """Get dimensions of a video file using ffprobe."""
    try:
        # Use ffprobe to get video dimensions
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height',
            '-of', 'json',
            str(file_path)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        
        if result.returncode != 0:
            print(f"⚠️  ffprobe error for {file_path.name}: {result.stderr.strip()}")
            return None
        
        data = json.loads(result.stdout)
        
        if 'streams' in data and len(data['streams']) > 0:
            stream = data['streams'][0]
            width = stream.get('width')
            height = stream.get('height')
            
            if width and height:
                return (width, height)
        
        print(f"⚠️  Could not extract dimensions from {file_path.name}")
        return None
        
    except FileNotFoundError:
        print("⚠️  ffprobe not found. Please install FFmpeg to process videos.")
        print("   Install with: brew install ffmpeg")
        return None
    except subprocess.TimeoutExpired:
        print(f"⚠️  Timeout processing {file_path.name}")
        return None
    except Exception as e:
        print(f"⚠️  Error processing {file_path.name}: {e}")
        return None


def determine_orientation(width: int, height: int, tolerance: float = 0.05) -> str:
    """
    Determine orientation based on aspect ratio.
    
    Args:
        width: Width in pixels
        height: Height in pixels
        tolerance: How close to 1:1 ratio to be considered "square" (default 5%)
    
    Returns:
        One of: LANDSCAPE, PORTRAIT, or SQUARE
    """
    if width == 0 or height == 0:
        return SQUARE
    
    ratio = width / height
    
    # Check if it's close enough to square (within tolerance of 1:1)
    if abs(ratio - 1.0) <= tolerance:
        return SQUARE
    elif width > height:
        return LANDSCAPE
    else:
        return PORTRAIT


def get_file_dimensions(file_path: Path) -> Optional[Tuple[int, int]]:
    """Get dimensions of any supported media file."""
    ext = file_path.suffix.lower()
    
    if ext in IMAGE_EXTENSIONS:
        return get_image_dimensions(file_path)
    elif ext in VIDEO_EXTENSIONS:
        return get_video_dimensions(file_path)
    else:
        return None


    file_index: dict,
    log_callback: Optional[Callable[[str], None]] = None
) -> None:
    """Process a single media file efficiently."""
    def log(msg: str):
        if log_callback:
            log_callback(msg)
        print(msg)

    try:
        # Skip files already in output folders
        if file_path.parent.name in categories:
            with print_lock:
                stats['skipped'] += 1
            return

        # Get dimensions
        dimensions = get_file_dimensions(file_path)
        
        if dimensions is None:
            with print_lock:
                stats['errors'] += 1
            return

        width, height = dimensions
        orientation = determine_orientation(width, height, tolerance)
        
        # Determine destination
        dest_dir = categories[orientation]
        dest_path = dest_dir / file_path.name
        
        # Handle filename conflicts
        if not dry_run:
            counter = 1
            while dest_path.exists():
                stem = file_path.stem
                suffix = file_path.suffix
                dest_path = dest_dir / f"{stem}_{counter}{suffix}"
                counter += 1
        
        with print_lock:
            file_index['count'] += 1
            progress = (file_index['count'] / total_files) * 100
            
            # File type indicator
            ext = file_path.suffix.lower()
            type_icon = "🎬" if ext in VIDEO_EXTENSIONS else "🖼️ "
            
            # Orientation icon
            if orientation == LANDSCAPE:
                orient_icon = "↔️ "
            elif orientation == PORTRAIT:
                orient_icon = "↕️ "
            else:
                orient_icon = "⬜"
            
            action = "Would copy" if dry_run else ("Copying" if copy_files else "Moving")
            
            log(f"[{file_index['count']}/{total_files}] ({progress:5.1f}%) {type_icon} {file_path.name}")
            log(f"      {orient_icon} {orientation} ({width}x{height}) → {dest_path.parent.name}/")
            
            if not dry_run:
                try:
                    if copy_files:
                        shutil.copy2(file_path, dest_path)
                    else:
                        shutil.move(file_path, dest_path)
                except Exception as e:
                    log(f"❌ Error during file operation: {e}")
                    stats['errors'] += 1
                    return

            stats[orientation] += 1
            
    except Exception as e:
        with print_lock:
            log(f"❌ Error processing {file_path.name}: {e}")
            stats['errors'] += 1


def sort_media_files(
    source_dir: str,
    output_dir: Optional[str] = None,
    copy_files: bool = True,
    tolerance: float = 0.05,
    dry_run: bool = False,
    max_workers: int = 8,
    log_callback: Optional[Callable[[str], None]] = None
) -> dict:
    """
    Sort media files by orientation using multi-threading.
    """
    source_path = Path(source_dir).resolve()
    
    if not source_path.exists() or not source_path.is_dir():
        if log_callback:
            log_callback(f"❌ Error: Invalid source directory: {source_path}")
        print(f"❌ Error: Invalid source directory: {source_path}")
        return {}
    
    # Set output directory
    output_path = Path(output_dir).resolve() if output_dir else source_path
    
    # Create output subdirectories
    categories = {
        LANDSCAPE: output_path / LANDSCAPE,
        PORTRAIT: output_path / PORTRAIT,
        SQUARE: output_path / SQUARE
    }
    
    if not dry_run:
        for category_path in categories.values():
            category_path.mkdir(parents=True, exist_ok=True)
    
    # Statistics
    stats = {
        LANDSCAPE: 0,
        PORTRAIT: 0,
        SQUARE: 0,
        'skipped': 0,
        'errors': 0
    }
    
    # Get all files in source directory
    all_extensions = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
    media_files = sorted([
        f for f in source_path.iterdir() 
        if f.is_file() and f.suffix.lower() in all_extensions
    ])
    
    if not media_files:
        msg = f"📂 No media files found in {source_path}"
        if log_callback:
            log_callback(msg)
        print(msg)
        return stats
    
    msg = f"\n{'🔍 DRY RUN - ' if dry_run else ''}Processing {len(media_files)} file(s) using {max_workers} threads...\n"
    if log_callback:
        log_callback(msg)
    print(msg)
    
    print_lock = threading.Lock()
    file_index = {'count': 0}
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(
                process_single_file,
                file_path,
                categories,
                copy_files,
                tolerance,
                dry_run,
                print_lock,
                stats,
                len(media_files),
                file_index,
                log_callback
            )
            for file_path in media_files
        ]
        
        for future in as_completed(futures):
            future.result()
    
    return stats


def print_stats(stats: dict, dry_run: bool = False):
    """Print sorting statistics."""
    if not stats:
        return
    
    print("\n" + "=" * 50)
    print("📊 SUMMARY" + (" (DRY RUN)" if dry_run else ""))
    print("=" * 50)
    print(f"  ↔️  Landscape: {stats.get(LANDSCAPE, 0)}")
    print(f"  ↕️  Portrait:  {stats.get(PORTRAIT, 0)}")
    print(f"  ⬜ Square:    {stats.get(SQUARE, 0)}")
    print(f"  ⏭️  Skipped:   {stats.get('skipped', 0)}")
    print(f"  ❌ Errors:    {stats.get('errors', 0)}")
    print("=" * 50)
    
    total = stats.get(LANDSCAPE, 0) + stats.get(PORTRAIT, 0) + stats.get(SQUARE, 0)
    if dry_run:
        print(f"\n✨ Would sort {total} file(s)")
    else:
        print(f"\n✨ Successfully sorted {total} file(s)")


def check_dependencies():
    """Check if required dependencies are available."""
    issues = []
    
    if not PIL_AVAILABLE:
        issues.append("Pillow (for image processing): pip install Pillow")
    
    # Check for ffprobe
    try:
        result = subprocess.run(['ffprobe', '-version'], capture_output=True, timeout=5)
        if result.returncode != 0:
            issues.append("FFmpeg/ffprobe (for video processing): brew install ffmpeg")
    except FileNotFoundError:
        issues.append("FFmpeg/ffprobe (for video processing): brew install ffmpeg")
    except:
        issues.append("FFmpeg/ffprobe (for video processing): brew install ffmpeg")
    
    return issues


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Sort photos and videos by orientation (Landscape, Portrait, Square)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/photos                    # Copy files to subfolders
  %(prog)s /path/to/photos --move             # Move files instead of copying
  %(prog)s /path/to/photos -o /path/to/output # Specify output directory
  %(prog)s /path/to/photos --dry-run          # Preview what would happen
        """
    )
    
    parser.add_argument(
        'source',
        nargs='?',
        help='Source directory containing media files'
    )
    
    parser.add_argument(
        '-o', '--output',
        help='Output directory (default: same as source)',
        default=None
    )
    
    parser.add_argument(
        '--move',
        action='store_true',
        help='Move files instead of copying'
    )
    
    parser.add_argument(
        '--tolerance',
        type=float,
        default=0.05,
        help='Tolerance for square detection (default: 0.05 = 5%%)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would happen without actually doing it'
    )
    
    parser.add_argument(
        '--check',
        action='store_true',
        help='Check dependencies and exit'
    )
    
    parser.add_argument(
        '--threads',
        type=int,
        default=8,
        help='Number of threads for parallel processing (default: 8)'
    )
    
    args = parser.parse_args()
    
    # Header
    print("\n" + "=" * 50)
    print("📁 MEDIA ORIENTATION SORTER")
    print("=" * 50)
    
    # Check dependencies
    issues = check_dependencies()
    
    if args.check:
        if issues:
            print("\n⚠️  Missing dependencies:")
            for issue in issues:
                print(f"   • {issue}")
            sys.exit(1)
        else:
            print("\n✅ All dependencies are installed!")
            sys.exit(0)
    
    if issues:
        print("\n⚠️  Warning - Some dependencies are missing:")
        for issue in issues:
            print(f"   • {issue}")
        print("\n   Some files may not be processed.\n")
    
    # Require source directory if not just checking
    if not args.source:
        parser.error("the following arguments are required: source")
    
    # Sort files
    stats = sort_media_files(
        source_dir=args.source,
        output_dir=args.output,
        copy_files=not args.move,
        tolerance=args.tolerance,
        dry_run=args.dry_run,
        max_workers=args.threads
    )
    
    print_stats(stats, args.dry_run)


if __name__ == '__main__':
    main()
