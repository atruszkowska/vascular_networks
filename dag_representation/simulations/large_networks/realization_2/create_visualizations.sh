# Automatically runs mst_narrow visualization
# for all networks

for i in {7..15}; do
    SUBDIR=dir_${i} \
    python3 auto_vis_network.py \
        --light \
        --no-legend \
        --no-title \
        --layout sfdp \
        --output mst_narrow_dir_${i}.png
done
