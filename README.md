# 📁 Media Orientation Sorter

A simple command-line tool that sorts photos and videos into **Landscape**, **Portrait**, or **Square** folders based on their aspect ratio.

## Features

- 🖼️ **Image Support**: JPG, PNG, GIF, BMP, TIFF, WebP, HEIC
- 🎬 **Video Support**: MP4, MOV, AVI, MKV, WMV, FLV, WebM, M4V
- 📊 **Smart Detection**: Configurable tolerance for "square" detection
- 🔒 **Safe by Default**: Copies files (with option to move)
- 👀 **Dry Run Mode**: Preview changes before committing

## Requirements

### Python Dependencies
```bash
pip install Pillow
```

### System Requirements
For video processing, you need **FFmpeg** installed:
```bash
# macOS (using Homebrew)
brew install ffmpeg
```

## Usage

### Basic Usage
```bash
# Sort files in a folder (copies to subfolders)
python sorter.py /path/to/your/media

# Preview what would happen without making changes
python sorter.py /path/to/your/media --dry-run
```

### Options
```bash
python sorter.py /path/to/media [OPTIONS]

Options:
  -o, --output DIR     Output to a different directory
  --move               Move files instead of copying
  --tolerance FLOAT    Square detection tolerance (default: 0.05 = 5%)
  --dry-run            Show what would happen without doing it
  --check              Check if all dependencies are installed
```

### Examples

```bash
# Copy files to Landscape/, Portrait/, Square/ subfolders
python sorter.py ~/Downloads/Photos

# Move files instead of copying
python sorter.py ~/Downloads/Photos --move

# Output to a different location
python sorter.py ~/Downloads/Photos -o ~/Sorted

# Preview first (recommended!)
python sorter.py ~/Downloads/Photos --dry-run

# Check dependencies
python sorter.py --check
```

## Output Structure

After running, your folder will look like:
```
/your/media/folder/
├── Landscape/
│   ├── wide_photo.jpg
│   ├── landscape_video.mp4
│   └── ...
├── Portrait/
│   ├── vertical_video.mp4
│   ├── portrait_photo.png
│   └── ...
├── Square/
│   ├── instagram_post.jpg
│   └── ...
└── (original files if using --copy, removed if using --move)
```

## How It Works

1. **Reads dimensions** from each image/video file
2. **Calculates aspect ratio** (width ÷ height)
3. **Categorizes**:
   - **Landscape**: width > height
   - **Portrait**: height > width  
   - **Square**: ratio within 5% of 1:1 (configurable)
4. **Copies or moves** files to the appropriate folder

## Tips

- Always use `--dry-run` first to preview changes
- Use `--tolerance 0.1` for a looser definition of "square" (10%)
- The script handles filename conflicts automatically
