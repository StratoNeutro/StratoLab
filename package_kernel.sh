#!/bin/bash
#
# Package kernel into AnyKernel3 flashable zip with DTB/DTBO support
# Run this script from OUTSIDE the kernel source directory
#

set -e

# Configuration
KERNEL_DIR="kernel_platform"
OUTPUT_DIR="out"
ANYKERNEL_DIR="AnyKernel3"
RELEASES_DIR="releases"
KERNEL_IMAGE="${OUTPUT_DIR}/arch/arm64/boot/Image-dtb"  # Changed from Image

# Check if kernel directory exists
[ ! -d "$KERNEL_DIR" ] && { echo "ERROR: Kernel directory '$KERNEL_DIR' not found"; exit 1; }

# Create releases directory
mkdir -p "$RELEASES_DIR"

# Version info
KERNEL_VERSION=$(cat "${OUTPUT_DIR}/include/config/kernel.release" 2>/dev/null || echo "unknown")
BRANCH=$(cd "$KERNEL_DIR" && git branch --show-current 2>/dev/null || echo "unknown")
BUILD_DATE=$(date +%Y%m%d-%H%M)

# Check if kernel image exists
[ ! -f "$KERNEL_IMAGE" ] && { echo "ERROR: Kernel Image not found at $KERNEL_IMAGE"; exit 1; }

# Clone AnyKernel3 if it doesn't exist
if [ ! -d "$ANYKERNEL_DIR" ]; then
    echo "==> Cloning AnyKernel3..."
    git clone --depth=1 -q https://github.com/osm0sis/AnyKernel3.git "$ANYKERNEL_DIR" 2>/dev/null
fi

cd "$ANYKERNEL_DIR" || exit 1

# Create updated anykernel.sh with DTB/DTBO support
cat > anykernel.sh << 'AKEOF'
# AnyKernel3 Ramdisk Mod Script
properties() { '
kernel.string=StratoKernel for OnePlus Nord N30
do.devicecheck=0
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=larry
device.name2=CPH2469
supported.versions=16
'; }

block=auto;
is_slot_device=1;
ramdisk_compression=auto;
patch_vbmeta_flag=auto;

. tools/ak3-core.sh;

# Dump boot and dtbo partitions
dump_boot;

# Flash kernel image
ui_print "- Flashing kernel image...";
write_boot;
ui_print "- Installation complete!";
AKEOF

cd ..

# Clean previous files
echo "==> Cleaning previous build artifacts..."
rm -f "${ANYKERNEL_DIR}"/Image* 2>/dev/null
rm -f "${ANYKERNEL_DIR}"/*.img 2>/dev/null
rm -rf "${ANYKERNEL_DIR}/modules" 2>/dev/null

# Copy kernel image
echo "==> Copying kernel image..."
cp "$KERNEL_IMAGE" "${ANYKERNEL_DIR}"

# Create version info
cat > "${ANYKERNEL_DIR}/version_info.txt" << EOF
StratoKernel ${KERNEL_VERSION}
Branch: ${BRANCH}
Date: ${BUILD_DATE}
Device: OnePlus Nord N30 (larry)

Build Info:
- Kernel: $(stat -c%s "$KERNEL_IMAGE" 2>/dev/null | awk '{printf "%.2f MB", $1/1024/1024}')
$([ -f "$DTB_IMAGE" ] && echo "- DTB:    $(stat -c%s "$DTB_IMAGE" 2>/dev/null | awk '{printf "%.2f KB", $1/1024}')")
$([ -f "$DTBO_IMAGE" ] && echo "- DTBO:   $(stat -c%s "$DTBO_IMAGE" 2>/dev/null | awk '{printf "%.2f KB", $1/1024}')")

Installation:
- Flash via TWRP/OrangeFox recovery
- Automatically handles A/B slots
EOF

# Create the zip
cd "$ANYKERNEL_DIR"
ZIP_NAME="StratoKernel-${BRANCH}-${BUILD_DATE}.zip"

echo "==> Creating flashable zip..."
zip -r9q "${ZIP_NAME}" * -x .git\* -x .github\* -x README.md -x "*.zip"

if [ -f "${ZIP_NAME}" ]; then
    mv "${ZIP_NAME}" "../${RELEASES_DIR}/"
    ZIP_SIZE_MB=$(stat -c%s "../${RELEASES_DIR}/${ZIP_NAME}" 2>/dev/null | awk '{printf "%.2f", $1/1024/1024}')
    
    echo "==============================================="
    echo "        Package created successfully!          "
    echo "==============================================="
    echo "File: ${ZIP_NAME}"
    echo "Size: ${ZIP_SIZE_MB} MB"
    echo "Location: ${RELEASES_DIR}/"
    echo ""
    echo "Contents:"
    echo "  ✓ Kernel Image"
    echo ""
    echo "Ready to flash via recovery!"
    echo "==============================================="
else
    echo "ERROR: Failed to create zip"
    exit 1
fi

cd ..
