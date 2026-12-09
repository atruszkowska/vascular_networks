#!/usr/bin/env python3

from pathlib import Path

realizations = [
    "new_optimization",
    "realization_2",
    "realization_3",
    "realization_4",
    "realization_5",
]

topologies = [
    "binary_fixed_len",
    "mst_fixed",
    "mst_narrow",
]

for realization in realizations:

    print("\n" + "=" * 70)
    print(realization)
    print("=" * 70)

    for topo in topologies:

        print(topo)

        fname = (
            Path(realization)
            / topo
            / "dir_7"
            / "run_optimization.py"
        )

        if not fname.exists():
            print(f"{topo:20s} : FILE NOT FOUND")
            continue

        x0_line = None

   #     with open(fname, "r") as f:
   #         for line in f:
   #             stripped = line.strip()

   #             if stripped.startswith("x0"):
   #                 x0_line = stripped
   #                 break

        with open(fname, "r") as f:
            for line in f:
                if line.strip().startswith("x0"):
                    # print the matching line
                    print(line, end="")
        
                    # print everything after it
                    for rest in f:
                        print(rest, end="")
                    break


#        if x0_line is None:
#            print(f"{topo:20s} : x0 NOT FOUND")
#        else:
#            print(f"{topo:20s} : {x0_line}")
