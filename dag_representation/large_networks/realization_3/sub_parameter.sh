#!/bin/bash

# --- Configuration ---
# The exact comment label in your files
SEARCH_LABEL="// Reactor min radius"
# The new value to put on the line following that label
NEW_VALUE="4e-4"

# --- Execution ---
echo "Updating parameters in all subdirectories..."

# Find graph_metadata.txt and parameters.txt within any 'templates' directory
find . -path "*/templates/*" \( -name "graph_metadata.txt" -o -name "parameters.txt" \) -type f | while read -r file; do
    
    # Use sed to find the label, jump to the next line (n), and replace its content (s/.*/)
    # We use | as a delimiter in sed to avoid clashing with the // in your label
    sed -i "\|$SEARCH_LABEL|{n;s|.*|$NEW_VALUE|;}" "$file"

    echo "Processed: $file"
done

echo "Done! Parameters updated."

