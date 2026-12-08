#!/bin/bash

for dir in */; do
	echo $dir
    (cd "$dir" && python3 "$1")
done

