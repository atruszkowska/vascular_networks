#!/bin/bash

top_dirs=(new_optimization realization_2 realization_3 realization_4 realization_5)
sub_dirs=(binary_fixed_len mst_fixed mst_narrow)
leaf_dirs=(dir_7 dir_15)

min_endpoints=
max_endpoints=
min_internal=
max_internal=

for top in "${top_dirs[@]}"; do
  for sub in "${sub_dirs[@]}"; do
    for leaf in "${leaf_dirs[@]}"; do

      path="$top/$sub/$leaf"
      outlet="$path/outlet_vertex_id.txt"
      pipe="$path/pipe_dimensions.txt"

      if [[ ! -f "$outlet" || ! -f "$pipe" ]]; then
        echo "Skipping missing: $path"
        continue
      fi

      endpoints=$(wc -w < "$outlet")
      lines=$(wc -l < "$pipe")
      internal=$((lines - endpoints))

      echo "$path:"
      echo "  Endpoints = $endpoints"
      echo "  Internal connections = $internal"

      # Track min/max endpoints
      [[ -z "$min_endpoints" || $endpoints -lt $min_endpoints ]] && min_endpoints=$endpoints
      [[ -z "$max_endpoints" || $endpoints -gt $max_endpoints ]] && max_endpoints=$endpoints

      # Track min/max internal
      [[ -z "$min_internal" || $internal -lt $min_internal ]] && min_internal=$internal
      [[ -z "$max_internal" || $internal -gt $max_internal ]] && max_internal=$internal

    done
  done
done

echo "=== SUMMARY ==="
echo "Endpoints: min = $min_endpoints, max = $max_endpoints"
echo "Internal connections: min = $min_internal, max = $max_internal"
