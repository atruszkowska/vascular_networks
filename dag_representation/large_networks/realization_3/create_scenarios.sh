#!/bin/bash

# Source directory
SRC="../../first_large_networks"

# Loop over all subdirectories in the source
for subdir in "$SRC"/*/; do
    # Get the name of the subdirectory (basename)
    name=$(basename "$subdir")
    
    # Create corresponding subdirectory in current directory
    mkdir -p "./$name"
    
    # Copy templates folder if it exists
    if [ -d "$subdir/templates" ]; then
        cp -r "$subdir/templates" "./$name/"
    fi
    
    # Copy all .py files (ignore if none)
    cp "$subdir"/*.py "./$name/" 2>/dev/null
done

echo "All subdirectories, templates, and .py files copied to current directory."

