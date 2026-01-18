#!/usr/bin/env python3
"""
Simple DTBO image creator
Creates Android DTBO images from DTB overlay files
"""

import struct
import sys
import os
from pathlib import Path

# DTBO image format constants
DT_TABLE_MAGIC = 0xD7B7AB1E
DT_TABLE_VERSION = 0
DTBO_PAGE_SIZE = 4096

def align(size, alignment):
    """Align size to alignment boundary"""
    return (size + alignment - 1) // alignment * alignment

def create_dtbo_image(dtbo_files, output_file, page_size=DTBO_PAGE_SIZE):
    """Create DTBO image from list of DTB files"""
    
    if not dtbo_files:
        print("ERROR: No DTBO files provided")
        return False
    
    print(f"Creating DTBO image with {len(dtbo_files)} entries...")
    
    # Read all DTB files
    dtb_data = []
    for dtbo_file in dtbo_files:
        if not os.path.exists(dtbo_file):
            print(f"ERROR: File not found: {dtbo_file}")
            return False
        
        with open(dtbo_file, 'rb') as f:
            data = f.read()
            dtb_data.append(data)
            print(f"  {Path(dtbo_file).name}: {len(data)} bytes")
    
    # Calculate header size
    # Header: magic(4) + total_size(4) + header_size(4) + dt_entry_size(4) + 
    #         dt_entry_count(4) + dt_entries_offset(4) + page_size(4) + version(4)
    header_size = 32
    dt_entry_size = 32  # Each entry: size(4) + offset(4) + id(4) + rev(4) + custom[4](16)
    dt_entries_size = dt_entry_size * len(dtbo_files)
    
    # Calculate offsets
    dt_entries_offset = header_size
    dtb_offset = align(header_size + dt_entries_size, page_size)
    
    # Build header
    header = struct.pack('<8I',
        DT_TABLE_MAGIC,        # magic
        0,                      # total_size (fill later)
        header_size,           # header_size
        dt_entry_size,         # dt_entry_size
        len(dtbo_files),       # dt_entry_count
        dt_entries_offset,     # dt_entries_offset
        page_size,             # page_size
        DT_TABLE_VERSION       # version
    )
    
    # Build DT entries
    dt_entries = b''
    current_offset = dtb_offset
    
    for i, data in enumerate(dtb_data):
        dtb_size = len(data)
        
        # Entry: size + offset + id + rev + custom[4]
        entry = struct.pack('<8I',
            dtb_size,          # dt_size
            current_offset,    # dt_offset
            i,                 # id
            0,                 # rev
            0, 0, 0, 0        # custom (flags, etc)
        )
        dt_entries += entry
        current_offset += align(dtb_size, page_size)
    
    # Calculate total size
    total_size = current_offset
    
    # Update header with total size
    header = struct.pack('<8I',
        DT_TABLE_MAGIC,
        total_size,
        header_size,
        dt_entry_size,
        len(dtbo_files),
        dt_entries_offset,
        page_size,
        DT_TABLE_VERSION
    )
    
    # Write output file
    with open(output_file, 'wb') as f:
        # Write header
        f.write(header)
        
        # Pad to dt_entries_offset
        padding = dt_entries_offset - len(header)
        if padding > 0:
            f.write(b'\x00' * padding)
        
        # Write DT entries
        f.write(dt_entries)
        
        # Pad to first DTB offset
        current_pos = f.tell()
        padding = dtb_offset - current_pos
        if padding > 0:
            f.write(b'\x00' * padding)
        
        # Write DTBs with padding
        for data in dtb_data:
            f.write(data)
            # Pad to page_size
            padding = align(len(data), page_size) - len(data)
            if padding > 0:
                f.write(b'\x00' * padding)
    
    output_size = os.path.getsize(output_file)
    print(f"\n✓ DTBO image created: {output_file}")
    print(f"  Size: {output_size} bytes ({output_size/1024:.2f} KB)")
    return True

def main():
    if len(sys.argv) < 3:
        print("Usage: mkdtimg.py create <output.img> [--page_size=4096] <dtbo1.dtb> <dtbo2.dtb> ...")
        print("       mkdtimg.py help")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "help":
        print("mkdtimg.py - Simple DTBO image creator")
        print("\nUsage:")
        print("  mkdtimg.py create <output.img> [--page_size=N] <input1.dtb> [input2.dtb ...]")
        print("\nOptions:")
        print("  --page_size=N    Page size for alignment (default: 4096)")
        sys.exit(0)
    
    if command != "create":
        print(f"ERROR: Unknown command: {command}")
        sys.exit(1)
    
    output_file = sys.argv[2]
    page_size = DTBO_PAGE_SIZE
    
    # Parse remaining arguments
    dtbo_files = []
    for arg in sys.argv[3:]:
        if arg.startswith('--page_size='):
            page_size = int(arg.split('=')[1])
        else:
            dtbo_files.append(arg)
    
    if not dtbo_files:
        print("ERROR: No input DTB files specified")
        sys.exit(1)
    
    success = create_dtbo_image(dtbo_files, output_file, page_size)
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()