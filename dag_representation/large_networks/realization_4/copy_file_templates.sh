source_file="$1"

for d in */; do
    cp "$source_file" "$d/templates/"
    echo "Copied to $d"
done

