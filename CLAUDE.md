# MagiskOnWSALocal - Project Memory

## Project Overview

Tool to integrate Magisk root and Google Apps (GApps) into Windows Subsystem for Android (WSA) locally, without using GitHub Actions.

- License: GNU AGPL v3
- Maintainer: LSPosed Contributors
- Supported host architectures: x86_64, aarch64 (Linux only)
- Supported WSA targets: ARM64 and x64

## Key Commands

```bash
# Main entry point - interactive TUI build wizard
./scripts/run.sh

# Install system dependencies
./scripts/install_deps.sh

# Install Python dependencies
pip3 install -r scripts/requirements.txt
```

## Project Structure

```
scripts/
  run.sh                  # Interactive TUI entry point (calls build.sh)
  build.sh                # Core build logic - downloads, extracts, patches WSA
  install_deps.sh         # Installs system package dependencies
  extractMagisk.py        # Extracts Magisk APK/zip
  extractWSA.py           # Extracts WSA package
  fixGappsProp.py         # Fixes GApps properties
  generateGappsLink.py    # Generates OpenGApps/MindTheGapps download URLs
  generateKernelSULink.py # Generates KernelSU download URL
  generateMagiskLink.py   # Generates Magisk download URL
  generateWSALinks.py     # Generates WSA download URLs (uses StoreLib API)
  getWSAMainVersion.py    # Gets the main WSA version number
  requirements.txt        # Python deps: requests
docs/
  README.md               # Main project documentation and FAQ
  KernelSU.md             # KernelSU integration guide
  Custom-GApps.md         # Custom GApps installation guide
download/                 # Downloaded packages cache (gitignored)
output/                   # Build output directory (gitignored)
arm64/                    # ARM64-specific files
x64/                      # x64-specific files
installer/                # WSA installer scripts
linker/                   # Linker-related files
xml/                      # XML configuration files
```

## Build System Notes

- `build.sh` runs with `sudo` for mount operations on system images
- Uses `mktemp` for a temporary work directory, cleaned up on exit via `trap`
- Downloads are cached in `../download/` relative to `scripts/`
- Output is placed in `../output/` relative to `scripts/`
- Supports `TMPDIR` environment variable for custom temp directory
- Key env file: `$WORK_DIR/ENV` - stores build environment variables

## Dependencies

**System packages (Debian/Ubuntu):**
`lzip patchelf e2fsprogs python3 python3-pip aria2 p7zip-full attr unzip sudo whiptail qemu-utils`

**openSUSE Tumbleweed:** same packages but `dialog` instead of `whiptail`, `qemu-tools` instead of `qemu-utils`

**Python:** `requests` (Python >= 3.7.2 required)

## Root Solutions

- `magisk` - Magisk (v24+ required, earlier versions have WSA bugs)
- `kernelsu` - KernelSU
- `none` - No root

## GApps Options

- OpenGApps (variants: pico, nano, micro, mini, full, stock, super) - Android 11 only, may not work on 12L/13
- MindTheGapps - recommended for Android 12L and 13

## Architecture Notes

- WSA images are mounted via Hyper-V (read-only in production), modified during build
- System modifications are done by mounting system.img, vendor.img, etc.
- Mount points: `system_root/`, `system_root/system/`, `system_root/vendor/`, `system_root/product/`, `system_root/system_ext/`
- Download list file: `download/download.list` (aria2 input format)

## Important Constraints

- Do NOT build using GitHub Actions on forks (wastes upstream quota)
- Magisk v24+ required (older versions don't work on WSA)
- OpenGApps only supports Android 11 builds (not 12L/13)
- System is read-only in running WSA (Hyper-V limitation) - use Magisk modules for system mods
