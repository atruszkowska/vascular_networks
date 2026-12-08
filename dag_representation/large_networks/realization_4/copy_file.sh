source_file="$1"

for d in */; do
    cp "$source_file" "$d"
    echo "Copied to $d"
done

