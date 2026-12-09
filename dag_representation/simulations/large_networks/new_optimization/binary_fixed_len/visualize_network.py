#!/usr/bin/env python3
"""
Unified Reactor Network Visualizer
=====================================
Auto-detects topology type (binary, MST, lattice) and applies
the best layout engine and rendering style for each.
 
CLI Usage:
    python3 visualize_network.py --light                          # Auto-detect everything
    python3 visualize_network.py --light --flow                   # Flow heatmap
    python3 visualize_network.py --light --no-legend              # Hide legend
    python3 visualize_network.py --light --topology binary        # Force topology
    python3 visualize_network.py --light --layout manifold        # Force layout
 
Programmatic Usage:
    import sys; sys.path.insert(0, '../../../scripts/')
    import visualize_network as viz
    viz.run(light=True, no_legend=True)
 
run() Parameters:
    light, flow, log_scale, topology, layout, cmap,
    no_legend, no_title, no_glow, no_gradient, output, dpi
 
CHANGES vs the original (for ACS paper figures):
    1. load_dimensions reads BOTH radius (col 2) and length (col 3) per edge.
    2. Bundle detection: parallel multi-edges between the same hub pair
       (e.g. 64 pipes for 0->1 in MST fixed) are detected at load time, collapsed
       to one representative edge with bundle_radius = sqrt(sum r_i^2).
    3. Orphan side-taps (nodes with outlet edges but no parent in the connections
       file) are reconnected to the nearest upstream trunk hub.
    4. Two new MST-aware layouts:
         - manifold:  linear trunk with side-taps and bottom fan-out (MST fixed)
         - twopi:     radial branching tree, rotated so inlet is at top (MST narrow)
       Auto-selected by trunk shape after bundle preprocessing.
    5. Leaf vessels taper to a sharp point in render_detailed (no thick endings).
    6. render_fast drops the outlet dot scatter so leaves taper visually too.
    7. Aspect ratio is now clamped so dot-style flat layouts don't stretch to 20:1.
"""
import argparse
import sys
import os
from pathlib import Path
from collections import defaultdict, Counter

import networkx as nx
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import matplotlib.colors as mcolors
from matplotlib.patches import Circle
from matplotlib.colors import Normalize, LogNorm
from matplotlib.lines import Line2D
from matplotlib.collections import LineCollection

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
#main_dir = "../newest_data/binary_fixed_len"
main_dir = "binary_fixed_len"#"mst_fixed"
sub_dir = "dir_7"

# ----- CONFIG -----
CONFIG = {
    "connections_file": f"{main_dir}/{sub_dir}/pipe_connections.txt",
    "dimensions_file": f"{main_dir}/{sub_dir}/pipe_dimensions.txt",
    "flow_file": f"{main_dir}/{sub_dir}/results_full_flow.txt",
    "outlets_file": f"{main_dir}/{sub_dir}/outlet_vertex_id.txt",
    "max_detailed_nodes": 5000,
    "max_graphviz_nodes": 20000,
    "max_figure_aspect": 3.0,
    "edge_cmap": "Reds",
    "cmap_floor": 0.25,
    "edge_alpha": 0.92,
    "vessel_thickness": 0.012,
    "curvature": 0.06,
    "curve_noise": 0.02,
    "shadow_darken": 0.45,
    "shadow_expand": 1.25,
    "highlight_brightness": 0.18,
    "highlight_offset": 0.20,
    "highlight_width": 0.15,
    "taper_leaves_to_point": True,
    "leaf_taper_factor": 0.04,
    "glow_enabled": True,
    "glow_layers": 3,
    "glow_expand": 1.8,
    "glow_alpha": 0.04,
    "simple_edge_alpha": 0.85,
    "simple_edge_width_min": 0.3,
    "simple_edge_width_max": 2.8,
    "simple_node_size": 10,
    "simple_node_alpha": 0.45,
    "simple_outlet_size": 40,
    "simple_inlet_size": 220,
    "inlet_color": "#cc0000",
    "inlet_size_mult": 1.0,
    "outlet_color": "#8B0000",
    "dpi": 300,
    "output_static": "reactor_visualization.png",
    "bg_gradient_enabled": True,
    "no_legend": False,
    "no_title": False,
}

THEMES = {
    "dark": {"bg_color": "#1a0808", "bg_center": [0.12, 0.04, 0.04],
             "bg_edge": [0.06, 0.01, 0.01], "text_color": "#ffcccc",
             "junction_color": "#cc4444", "legend_edge": "#442222",
             "legend_bg": "#1a0808"},
    "light": {"bg_color": "#fff5ee", "bg_center": [1.00, 0.965, 0.935],
              "bg_edge": [0.94, 0.90, 0.87], "text_color": "#2a0a0a",
              "junction_color": "#cc4444", "legend_edge": "#ddcccc",
              "legend_bg": "#fff5ee"},
}


# ----- DATA LOADING -----
def load_raw_connections(filepath):
    path = Path(filepath)
    if not path.exists():
        print(f"Error: '{filepath}' not found.")
        sys.exit(1)
    raw = []
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2:
                u, v = int(parts[0]), int(parts[1])
                eid = int(parts[2]) if len(parts) > 2 else -1
                raw.append((u, v, eid))
    return raw


def load_dimensions(filepath):
    dims = {}
    path = Path(filepath)
    if not path.exists():
        return dims
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2:
                eid = int(parts[0])
                r = float(parts[1])
                L = float(parts[2]) if len(parts) > 2 else 1.0
                dims[eid] = (r, L)
    return dims


def load_flow_rates(filepath):
    flows = {}
    path = Path(filepath)
    if not path.exists():
        return flows
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) == 3:
                u, v = int(parts[0]), int(parts[1])
                flow = abs(float(parts[2]))
                flows[(u, v)] = flow
                flows[(v, u)] = flow
    return flows


def load_outlets(filepath):
    path = Path(filepath)
    if not path.exists():
        return set()
    with open(path) as f:
        return set(int(x) for x in f.read().split())


def detect_inlet(G):
    roots = [n for n in G.nodes() if G.in_degree(n) == 0]
    return roots[0] if roots else 0


# ----- BUNDLE PREPROCESSING -----
def build_graph(raw_edges, dims):
    """Build the graph. If parallel-edge bundles are detected, collapse them
    and reconnect orphan side-taps. Sets G.graph['has_bundles']."""
    pair_counts = Counter((u, v) for u, v, _ in raw_edges)
    has_bundles = any(n >= 2 for n in pair_counts.values())

    G = nx.DiGraph()
    G.graph['has_bundles'] = has_bundles

    by_pair = defaultdict(list)
    for u, v, eid in raw_edges:
        by_pair[(u, v)].append(eid)

    for (u, v), eids in by_pair.items():
        radii = [dims[e][0] for e in eids if e in dims]
        lengths = [dims[e][1] for e in eids if e in dims]
        single_r = float(np.mean(radii)) if radii else 5e-4
        length = float(np.mean(lengths)) if lengths else 1.0
        bundle_r = float(np.sqrt(sum(r * r for r in radii))) if radii else single_r
        G.add_edge(u, v, id=eids[0],
                   radius=bundle_r, single_radius=single_r,
                   length=length, multiplicity=len(eids))

    if not has_bundles:
        return G

    inlet = detect_inlet(G)
    reachable = nx.descendants(G, inlet) | {inlet}
    orphans = [n for n in G.nodes()
               if G.in_degree(n) == 0 and G.out_degree(n) > 0 and n != inlet]
    n_bundles = sum(1 for v in pair_counts.values() if v >= 2)

    if orphans:
        reachable_sorted = sorted(reachable)
        n_recon = 0
        for orphan in orphans:
            attach_hub = reachable_sorted[0]
            for hub in reachable_sorted:
                if hub <= orphan and hub in reachable:
                    attach_hub = hub
                elif hub > orphan:
                    break
            out_target = next(iter(G.successors(orphan)), None)
            if out_target is None:
                continue
            d = G[orphan][out_target]
            G.add_edge(attach_hub, orphan, id=-1,
                       radius=d['radius'], single_radius=d['single_radius'],
                       length=d['length'], multiplicity=1, virtual=True)
            n_recon += 1
        print(f"  Bundle preprocess: {n_bundles} bundles, {n_recon} orphan taps reconnected")
    else:
        print(f"  Bundle preprocess: {n_bundles} bundles, no orphan taps")

    return G


def detect_trunk_shape(G, inlet):
    """Classify trunk: 'linear' (manifold) vs 'branching' (real tree).

    Two cases:
      - bundled data: 'branching' if more than one hub emits multiple bundles,
        else 'linear'.
      - non-bundled data: walk the single-child chain from the inlet. If it
        runs several segments and then fans out (one node with many children),
        that's a linear manifold. Otherwise it's a branching tree.
    """
    bundle_out = defaultdict(int)
    has_bundle = False
    for u, v, d in G.edges(data=True):
        if d.get('multiplicity', 1) >= 2:
            bundle_out[u] += 1
            has_bundle = True
    if has_bundle:
        return 'branching' if any(c > 1 for c in bundle_out.values()) else 'linear'

    # No bundles: check for a single-child trunk chain ending in a fan-out.
    chain = [inlet]
    while True:
        cur = chain[-1]
        kids = list(G.successors(cur))
        if len(kids) != 1 or kids[0] in chain:
            break
        chain.append(kids[0])
    # A linear manifold = a real stem (>= 3 chain nodes) whose final node
    # fans out to many children (or is the end of a pure distribution trunk).
    if len(chain) >= 3:
        last = chain[-1]
        if G.out_degree(last) >= 2 or G.out_degree(last) == 0:
            return 'linear'
    return 'branching'


def detect_topology(G):
    cwd = os.path.basename(os.getcwd())
    parent = os.path.basename(os.path.dirname(os.getcwd()))
    grand = os.path.basename(os.path.dirname(os.path.dirname(os.getcwd())))
    hint = f"{grand}/{parent}/{cwd}".lower()
    if "lattice" in hint: return "lattice"
    # Check 'binary' BEFORE 'fixed'/'narrow'/'mst' — a directory named
    # 'binary_fixed_large' should map to binary, not mst.
    if "binary" in hint: return "binary"
    if "mst" in hint or "fixed" in hint or "narrow" in hint: return "mst"

    # Structural detection (used when path hint doesn't disambiguate).
    # Done BEFORE the has_bundles check so binary trees with bundle edges
    # (e.g. binary_fixed_len where each edge is a bundle of parallel pipes)
    # are correctly classified by their shape, not by bundle presence.
    out_deg = [G.out_degree(n) for n in G.nodes()]
    if not out_deg: return "binary"
    max_out = max(out_deg)
    dc = defaultdict(int)
    for d in out_deg: dc[d] += 1
    n = G.number_of_nodes()
    if (dc.get(1, 0) + dc.get(2, 0)) / max(n, 1) > 0.85 and max_out <= 3:
        return "lattice"
    internal = [m for m in G.nodes() if G.out_degree(m) > 0]
    if internal and sum(1 for m in internal if G.out_degree(m) == 2) / len(internal) > 0.85:
        return "binary"
    if G.graph.get('has_bundles', False): return "mst"
    if internal and sum(1 for m in internal if G.out_degree(m) == 2) / len(internal) > 0.6:
        return "binary"
    return "mst"


# ----- LAYOUT ENGINES -----
def _bfs_layout(G):
    inlet = detect_inlet(G)
    try:
        layers = dict(nx.shortest_path_length(G, source=inlet))
    except Exception:
        layers = {n: 0 for n in G.nodes()}
    by_layer = defaultdict(list)
    for node, depth in layers.items():
        by_layer[depth].append(node)
    max_d = max(by_layer.keys()) if by_layer else 0
    pos = {}
    for depth, nodes in by_layer.items():
        for i, nd in enumerate(sorted(nodes)):
            pos[nd] = (i - len(nodes) / 2.0, max_d - depth)
    print(f"  BFS layout: {len(by_layer)} layers")
    return pos


def _grid_layout(G):
    outs = {n for n in G.nodes() if G.out_degree(n) == 0}
    grid_nodes = sorted(n for n in G.nodes() if n not in outs)
    if not grid_nodes: grid_nodes = sorted(G.nodes())
    n_grid = len(grid_nodes)
    cols = int(np.ceil(np.sqrt(n_grid)))
    pos = {}
    for idx, node in enumerate(grid_nodes):
        row, col = idx // cols, idx % cols
        if row % 2 == 1: col = cols - 1 - col
        pos[node] = (col, -row)
    for node in outs:
        for parent in G.predecessors(node):
            if parent in pos:
                px, py = pos[parent]; pos[node] = (px, py - 0.5); break
        if node not in pos: pos[node] = (0, 0)
    print(f"  Grid layout: {n_grid} grid, {len(outs)} outlets")
    return pos


def _place_bristles(taps, hub, hub_y, pos, G, rng,
                    y_range, x_max, y_start_offset=0.0):
    """Distribute side-taps as alternating-side bristles along a y-strip.
    Bounded x_max prevents runaway spread when n is large."""
    n = len(taps)
    if n == 0:
        return
    for j, k in enumerate(sorted(taps)):
        side = 1 if j % 2 == 0 else -1
        # Distribute index along the y-strip
        t = (j / (n - 1)) if n > 1 else 0.5
        y_anchor = hub_y - y_start_offset - t * y_range
        el = G[hub][k]['length']
        ang = np.deg2rad(85 + rng.uniform(-8, 8))
        # x-extent bounded by both edge length and x_max
        x_pos = side * min(el * np.sin(ang), x_max)
        y_pos = y_anchor - el * np.cos(ang) * 0.25
        pos[k] = (x_pos, y_pos)
        # Outlet (single grandchild of each tap)
        for gc in G.successors(k):
            gl = G[k][gc]['length']
            pos[gc] = (x_pos + side * gl * 0.85, y_pos - gl * 0.1)


def _place_fanout(fan, hub, hub_y, pos, G, rng, arc_deg=164):
    """Spread fan-out children in a wide arc below the hub."""
    n = len(fan)
    if n == 0:
        return
    half = arc_deg / 2.0
    for j, k in enumerate(sorted(fan)):
        ang = 0 if n == 1 else np.deg2rad(-half + arc_deg * j / (n - 1))
        el = G[hub][k]['length']
        jit = rng.uniform(-0.05, 0.05) * el
        x = (el + jit) * np.sin(ang)
        y = hub_y - (el + jit) * np.cos(ang)
        pos[k] = (x, y)
        for gc in G.successors(k):
            gl = G[k][gc]['length']
            pos[gc] = (x + gl * np.sin(ang) * 0.85,
                       y - gl * np.cos(ang) * 0.85)


def _manifold_layout(G, inlet, seed=42):
    """Linear-trunk MST: vertical trunk, side-taps as bounded bristles
    along each segment, fan-out as a wide arc below the last hub.
    Scales gracefully from O(10) to O(10^4) side-taps per hub.

    Trunk detection works two ways:
      - bundled data: follow the parallel-pipe bundle child (multiplicity >= 2)
      - non-bundled data: follow the single chain of nodes until a node fans
        out to many children (the manifold's fan-out hub).
    """
    rng = np.random.default_rng(seed)

    # Identify whether this graph actually has bundle edges
    has_bundles = any(d.get('multiplicity', 1) >= 2 for _, _, d in G.edges(data=True))

    trunk_chain = [inlet]
    if has_bundles:
        while True:
            cur = trunk_chain[-1]
            bundle_kids = [v for v in G.successors(cur)
                           if G[cur][v].get('multiplicity', 1) >= 2]
            if not bundle_kids or bundle_kids[0] in trunk_chain:
                break
            trunk_chain.append(bundle_kids[0])
    else:
        # No bundles: the trunk is the chain of low-out-degree nodes leading
        # to the fan-out hub. Walk while the current node has exactly one child
        # (or follow the child whose subtree is largest at minor splits).
        while True:
            cur = trunk_chain[-1]
            kids = list(G.successors(cur))
            if len(kids) != 1:
                break  # reached the fan-out hub (or a leaf)
            nxt = kids[0]
            if nxt in trunk_chain:
                break
            trunk_chain.append(nxt)

    trunk_y = [0.0]
    for i in range(1, len(trunk_chain)):
        trunk_y.append(trunk_y[-1] - G[trunk_chain[i-1]][trunk_chain[i]]['length'])

    pos = {hub: (0.0, y) for hub, y in zip(trunk_chain, trunk_y)}
    last_hub = trunk_chain[-1]
    last_y = trunk_y[-1]

    # Mean trunk segment length — used to bound x-spread
    seg_lens = [abs(trunk_y[i+1] - trunk_y[i]) for i in range(len(trunk_y)-1)]
    mean_seg = float(np.mean(seg_lens)) if seg_lens else 0.1
    if mean_seg < 1e-9:
        mean_seg = 0.1
    # Bristles extend at most ~half a trunk-segment outward
    bristle_x_max = mean_seg * 0.5

    # Adaptive fan/tap threshold: at the last hub, fan-out edges are the
    # long ones, side-taps the short ones. With bundled data lengths cluster
    # around ~0.05/0.1; with single-pipe data they may differ, so split at the
    # median length of the last hub's children rather than a hardcoded value.
    last_kids = [c for c in G.successors(last_hub) if c not in trunk_chain]
    if last_kids:
        last_lens = sorted(G[last_hub][c]['length'] for c in last_kids)
        # If the children's lengths are bimodal we split at the gap; otherwise
        # treat them all as fan-out (common for clean manifolds).
        med_len = last_lens[len(last_lens) // 2]
        # Use 0.07 if lengths look like the classic bundled data, else median.
        fan_thresh = 0.07 if (max(last_lens) > 0.07 > min(last_lens)) else med_len * 0.5
    else:
        fan_thresh = 0.07

    for i, hub in enumerate(trunk_chain):
        kids = [c for c in G.successors(hub) if c not in trunk_chain]
        if not kids:
            continue

        if hub == last_hub:
            # Separate the long fan-out edges from the short bottom-of-trunk taps
            fan = [c for c in kids if G[hub][c]['length'] > fan_thresh]
            taps = [c for c in kids if G[hub][c]['length'] <= fan_thresh]
            # If everything is one class, treat all as fan-out (manifold end)
            if not fan:
                fan, taps = taps, []
            # Bottom-of-trunk taps: a short bristle band right at the last hub,
            # ABOVE the fan-out so they read as belonging to the last trunk segment.
            tap_band = mean_seg * 0.35
            _place_bristles(taps, hub, last_y, pos, G, rng,
                            y_range=tap_band, x_max=bristle_x_max,
                            y_start_offset=-tap_band * 0.6)  # band ABOVE last hub
            # Fan-out below the last hub
            _place_fanout(fan, hub, last_y, pos, G, rng, arc_deg=160)
        else:
            # Intermediate hub: bristles along this trunk segment to the next hub
            seg_height = abs(trunk_y[i+1] - trunk_y[i])
            if seg_height < 1e-9:
                seg_height = mean_seg
            _place_bristles(kids, hub, trunk_y[i], pos, G, rng,
                            y_range=seg_height * 0.8,
                            x_max=bristle_x_max,
                            y_start_offset=seg_height * 0.1)

    # Safety net: guarantee every node has a position so downstream renderers
    # never KeyError. Any node missed by the trunk/bristle/fan logic (e.g. a
    # grandchild deeper than one level, or a node on an unexpected branch) is
    # placed near its parent if positioned, else at the inlet.
    for node in G.nodes():
        if node not in pos:
            parent = next(iter(G.predecessors(node)), None)
            if parent is not None and parent in pos:
                px, py = pos[parent]
                el = G[parent][node].get('length', mean_seg)
                pos[node] = (px + rng.uniform(-1, 1) * el * 0.3, py - el)
            else:
                pos[node] = (0.0, 0.0)

    print(f"  Manifold layout: trunk depth {len(trunk_chain)}, {len(pos)} nodes")
    return pos


def _rotate_inlet_to_top(pos, inlet):
    """Rotate the layout so the inlet ends up at the top of the figure.
    Rotates around the centroid (not the inlet) so the inlet actually moves."""
    if inlet not in pos:
        return pos
    inlet_xy = np.array(pos[inlet], dtype=float)
    other = np.array([pos[n] for n in pos if n != inlet], dtype=float)
    if len(other) == 0:
        return pos
    centroid = other.mean(axis=0)
    # Angle from centroid to inlet (what direction the inlet currently sits in).
    # We want this direction to be "up" (+y), i.e. angle = π/2.
    cur_angle = np.arctan2(inlet_xy[1] - centroid[1], inlet_xy[0] - centroid[0])
    rot = np.pi / 2 - cur_angle
    c, s = np.cos(rot), np.sin(rot)
    new_pos = {}
    for n, (x, y) in pos.items():
        dx, dy = x - centroid[0], y - centroid[1]
        new_pos[n] = (c * dx - s * dy + centroid[0],
                      s * dx + c * dy + centroid[1])
    return new_pos


def _twopi_top_layout(G, inlet):
    """Radial twopi layout with inlet rotated to the top of the figure."""
    for name, fn in [
        ("pygraphviz", lambda: nx.nx_agraph.graphviz_layout(G, prog="twopi", root=inlet)),
        ("pydot", lambda: nx.nx_pydot.graphviz_layout(G, prog="twopi")),
    ]:
        try:
            pos = fn()
            pos = _rotate_inlet_to_top(pos, inlet)
            print(f"  Layout: {name} (twopi → inlet at top)")
            return pos
        except Exception:
            continue
    print("  twopi unavailable; spring fallback")
    return _rotate_inlet_to_top(nx.spring_layout(G, seed=42), inlet)


def _graphviz_layout(G, prog):
    for name, fn in [
        ("pygraphviz", lambda: nx.nx_agraph.graphviz_layout(G, prog=prog)),
        ("pydot", lambda: nx.nx_pydot.graphviz_layout(G, prog=prog)),
    ]:
        try:
            pos = fn()
            print(f"  Layout: {name} ({prog})")
            return pos
        except Exception:
            continue
    return None


def compute_layout(G, topology, layout_override=None, organic=False):
    n = G.number_of_nodes()
    inlet = detect_inlet(G)
    has_bundles = G.graph.get('has_bundles', False)
    print(f"  Computing layout for {n} nodes (topology: {topology}, bundles: {has_bundles})...")

    if layout_override == "manifold":
        shape = detect_trunk_shape(G, inlet)
        if shape == "branching":
            print("  WARNING: --layout manifold requested but trunk shape is "
                  "'branching'. The manifold layout assumes a single trunk chain; "
                  "on a branching network (e.g. mst_narrow) the output will likely "
                  "look tangled. Use autodetect or --layout sfdp/twopi instead.")
        return _manifold_layout(G, inlet)
    if layout_override == "twopi":    return _twopi_top_layout(G, inlet)
    if layout_override == "grid":     return _grid_layout(G)
    if layout_override == "bfs":      return _bfs_layout(G)
    if layout_override in ("dot", "sfdp", "neato", "circo"):
        pos = _graphviz_layout(G, layout_override)
        if pos:
            return pos if layout_override == "dot" else _rotate_inlet_to_top(pos, inlet)

    if organic:
        return nx.kamada_kawai_layout(G) if n < 5000 else nx.spring_layout(G)

    if topology == "lattice":
        return _grid_layout(G)

    if topology == "mst":
        shape = detect_trunk_shape(G, inlet)
        print(f"  Trunk shape: {shape}")
        if shape == 'linear':
            return _manifold_layout(G, inlet)
        # Branching MST: twopi for small (clean radial, inlet at top),
        # sfdp for large (organic vasculature; twopi creates spoke artifacts).
        if n > 5000:
            print("  Large branching MST → sfdp (organic)")
            pos = _graphviz_layout(G, "sfdp")
            if pos:
                return _rotate_inlet_to_top(pos, inlet)
            print("  sfdp unavailable → falling back to twopi")
        return _twopi_top_layout(G, inlet)

    # Binary trees:
    #   small (n < 5000) → twopi gives a clean exploded radial — branches are
    #     angularly distinguishable and the polygon renderer produces real
    #     vasculature aesthetics.
    #   large (n > 5000) → sfdp gives organic fractal vasculature (twopi
    #     collapses to a solid-ring target at this scale; dot becomes a flat bar).
    # NOTE: this is checked BEFORE the max_graphviz_nodes/BFS guard, because
    # sfdp handles large graphs well and BFS produces an unhelpful
    # stack-by-depth shape (spike + flat fan) for balanced binary trees.
    if topology == "binary":
        if n > 5000:
            print("  Large binary tree → sfdp (organic fractal)")
            pos = _graphviz_layout(G, "sfdp")
            if pos:
                return _rotate_inlet_to_top(pos, inlet)
            print("  sfdp unavailable → falling back to BFS layout")
            return _bfs_layout(G)
        else:
            return _twopi_top_layout(G, inlet)

    if n > CONFIG["max_graphviz_nodes"]:
        return _bfs_layout(G)
    pos = _graphviz_layout(G, "dot")
    return pos if pos else _bfs_layout(G)


# ----- EDGE PROPERTIES -----
def get_trimmed_cmap(name, floor=0.25):
    try:
        base = plt.colormaps.get_cmap(name)
    except AttributeError:
        base = cm.get_cmap(name)
    return mcolors.LinearSegmentedColormap.from_list(
        f"{name}_t", base(np.linspace(floor, 1.0, 256)))


def compute_edge_properties(G, inlet, flows, cmap_name, use_flow, use_log):
    cmap = get_trimmed_cmap(cmap_name, CONFIG["cmap_floor"])
    try:
        depths = dict(nx.shortest_path_length(G, source=inlet))
    except Exception:
        depths = {}
    max_d = max(depths.values()) if depths else 1
    radii = [d.get('radius', 5e-4) for _, _, d in G.edges(data=True)]
    max_rad = max(radii) if radii else 1.0

    if use_flow and flows:
        raw = np.array([flows.get((u, v), 0.0) for u, v in G.edges()])
        max_flow = raw.max() if raw.max() > 0 else 1.0
        min_fp = raw[raw > 0].min() if np.any(raw > 0) else 1e-12
        norm = (LogNorm(vmin=max(min_fp, 1e-12), vmax=max_flow)
                if use_log and max_flow / max(min_fp, 1e-30) > 10
                else Normalize(vmin=0, vmax=max_flow))
    else:
        norm = Normalize(vmin=0, vmax=max_d)

    props = {}
    for u, v, data in G.edges(data=True):
        r = data.get('radius', max_rad * 0.3)
        w_norm = r / max_rad
        val = flows.get((u, v), 0.0) if (use_flow and flows) else depths.get(u, 0)
        props[(u, v)] = {"color": cmap(norm(val)), "w_norm": w_norm}
    return props, cmap, norm, depths


# ----- BEZIER + HELPERS -----
def bezier_curve(p0, p1, ctrl, n=40):
    t = np.linspace(0, 1, n).reshape(-1, 1)
    return (1-t)**2 * p0 + 2*(1-t)*t * ctrl + t**2 * p1


def bezier_normals(p0, p1, ctrl, n=40):
    t = np.linspace(0, 1, n).reshape(-1, 1)
    tans = 2*(1-t)*(ctrl-p0) + 2*t*(p1-ctrl)
    L = np.maximum(np.linalg.norm(tans, axis=1, keepdims=True), 1e-12)
    tans = tans / L
    return np.column_stack([-tans[:, 1], tans[:, 0]])


def make_ctrl_point(p0, p1, curvature, sign=1):
    mid = (p0 + p1) / 2
    diff = p1 - p0
    L = np.linalg.norm(diff)
    perp = np.array([-diff[1], diff[0]]) / max(L, 1e-12)
    noise = (np.random.random() - 0.5) * CONFIG["curve_noise"]
    return mid + perp * (curvature + noise) * L * sign


def draw_background(ax, extent):
    if not CONFIG["bg_gradient_enabled"]: return
    res = 200
    x = np.linspace(0, 1, res)
    X, Y = np.meshgrid(x, x)
    dist = np.sqrt((X - 0.5)**2 + (Y - 0.5)**2) / 0.707
    img = np.zeros((res, res, 3))
    for c in range(3):
        img[:, :, c] = CONFIG["bg_center"][c] + (CONFIG["bg_edge"][c] - CONFIG["bg_center"][c]) * dist
    ax.imshow(np.clip(img, 0, 1), extent=extent, aspect="auto", zorder=0, interpolation="bilinear")


def auto_figure(pos):
    all_xy = np.array(list(pos.values()))
    xy_min, xy_max = all_xy.min(axis=0), all_xy.max(axis=0)
    xy_range = np.maximum(xy_max - xy_min, 1e-6)
    aspect_raw = xy_range[0] / xy_range[1]
    aspect = np.clip(aspect_raw, 1 / CONFIG["max_figure_aspect"], CONFIG["max_figure_aspect"])
    fig_h = 14
    fig_w = fig_h * aspect * 1.05
    pad = xy_range * 0.06
    extent = [xy_min[0] - pad[0], xy_max[0] + pad[0],
              xy_min[1] - pad[1], xy_max[1] + pad[1]]
    return fig_w, fig_h, extent, max(xy_range)


def draw_legend(ax, cmap, n_outlets, use_flow, topology):
    if CONFIG["no_legend"]: return
    elements = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=CONFIG["inlet_color"],
               markersize=10, label="Inlet", linestyle="None"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=CONFIG["outlet_color"],
               markersize=6, label=f"Outlets ({n_outlets})", linestyle="None"),
        Line2D([0], [0], color=cmap(0.0), linewidth=4, label="Low flow" if use_flow else "Shallow"),
        Line2D([0], [0], color=cmap(1.0), linewidth=4, label="High flow" if use_flow else "Deep"),
    ]
    leg = ax.legend(handles=elements, loc="upper left",
                    facecolor=CONFIG.get("legend_bg", CONFIG["bg_color"]),
                    edgecolor=CONFIG.get("legend_edge", "gray"),
                    fontsize=12, framealpha=0.85)
    for t in leg.get_texts():
        t.set_color(CONFIG["text_color"])


def draw_title(ax, use_flow, topology):
    if CONFIG["no_title"]: return
    titles = {
        "binary": "Reactor Topology: Vascular Overview",
        "mst": "Reactor Topology: MST Network",
        "lattice": "Reactor Topology: Lattice Network",
    }
    title = "Microreactor Flow Distribution" if use_flow else titles.get(topology, "Reactor Topology")
    ax.set_title(title, color=CONFIG["text_color"], fontsize=20, pad=20, fontfamily="serif")


def _draw_colorbar(fig, ax, cmap, norm):
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, fraction=0.03, pad=0.02, shrink=0.7)
    cbar.set_label("Flow Rate (kg/s)", color=CONFIG["text_color"], fontsize=12)
    cbar.ax.yaxis.set_tick_params(color=CONFIG["text_color"])
    plt.setp(cbar.ax.get_yticklabels(), color=CONFIG["text_color"])


# ----- RENDERERS -----
def render_simple(G, pos, inlet, outlet_ids, edge_props, cmap, norm, depths,
                  output_path, dpi, use_flow, topology):
    print(f"  Rendering simple ({topology})...")
    fig_w, fig_h, extent, _ = auto_figure(pos)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), facecolor=CONFIG["bg_color"])
    ax.set_facecolor(CONFIG["bg_color"])
    draw_background(ax, extent)

    edge_colors, edge_widths = [], []
    for u, v in G.edges():
        p = edge_props.get((u, v), {"color": (0.5, 0.2, 0.2, 1), "w_norm": 0.3})
        edge_colors.append(p["color"])
        edge_widths.append(CONFIG["simple_edge_width_min"]
                           + p["w_norm"] * (CONFIG["simple_edge_width_max"] - CONFIG["simple_edge_width_min"]))
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color=edge_colors,
                           alpha=CONFIG["simple_edge_alpha"], width=edge_widths, arrows=False)
    junctions = [n for n in G if n != inlet and n not in outlet_ids]
    if junctions:
        nx.draw_networkx_nodes(G, pos, ax=ax, nodelist=junctions,
                               node_color=CONFIG["junction_color"],
                               node_size=CONFIG["simple_node_size"],
                               alpha=CONFIG["simple_node_alpha"], linewidths=0)
    valid_out = [n for n in outlet_ids if n in G]
    if valid_out:
        nx.draw_networkx_nodes(G, pos, ax=ax, nodelist=valid_out,
                               node_color=CONFIG["outlet_color"],
                               node_size=CONFIG["simple_outlet_size"],
                               linewidths=0.3, edgecolors=CONFIG["text_color"])
    nx.draw_networkx_nodes(G, pos, ax=ax, nodelist=[inlet],
                           node_color=CONFIG["inlet_color"],
                           node_size=CONFIG["simple_inlet_size"],
                           linewidths=0.5, edgecolors=CONFIG["text_color"])
    draw_title(ax, use_flow, topology)
    draw_legend(ax, cmap, len(valid_out), use_flow, topology)
    if use_flow: _draw_colorbar(fig, ax, cmap, norm)
    ax.axis("off"); fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight", facecolor=CONFIG["bg_color"])
    print(f"  Saved -> {output_path}")
    plt.close(fig)


def render_fast(G, pos, inlet, outlet_ids, edge_props, cmap, norm, depths,
                output_path, dpi, use_flow, topology):
    """Hybrid fast renderer for very large networks:
      - Bundle / trunk edges (high w_norm or multiplicity>=2) render as
        data-unit polygons so thickness scales with figure size.
      - All other edges render as a single LineCollection (fast).
    Result: trunk is clearly visible even at 60k+ edges; leaves stay thin."""
    print(f"  Fast hybrid render ({G.number_of_nodes()} nodes, {G.number_of_edges()} edges)...")
    fig_w, fig_h, extent, data_span = auto_figure(pos)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), facecolor=CONFIG["bg_color"])
    ax.set_facecolor(CONFIG["bg_color"])
    draw_background(ax, extent)

    max_depth = max(depths.values()) if depths else 1

    # Determine a radius-based trunk threshold for non-bundle data.
    # In bundled data, multiplicity>=2 marks the trunk. In single-pipe data
    # (e.g. mst_fixed without parallel pipes), the trunk pipes are simply the
    # high-radius edges, so flag edges whose radius is well above the median.
    all_radii = [d.get('radius', 1e-4) for _, _, d in G.edges(data=True)]
    med_radius = float(np.median(all_radii)) if all_radii else 1e-4
    has_any_bundle = any(d.get('multiplicity', 1) >= 2 for _, _, d in G.edges(data=True))
    radius_trunk_thresh = med_radius * 1.8  # edges thicker than this read as trunk

    # Detect a single-chain manifold trunk: walk from the inlet following
    # single-child nodes. If such a chain exists (no bundles, no side branches
    # until a fan-out), we render the WHOLE chain at uniform width so it reads
    # as one clean stem rather than tapering to a hairline.
    manifold_chain = set()
    if not has_any_bundle:
        chain = [inlet]
        while True:
            cur = chain[-1]
            kids = list(G.successors(cur))
            if len(kids) != 1 or kids[0] in chain:
                break
            chain.append(kids[0])
        if len(chain) >= 3:  # a real stem, not just a couple of nodes
            manifold_chain = set(zip(chain[:-1], chain[1:]))

    # ---- Pass 1: collect leaf edges for LineCollection ----
    leaf_segments, leaf_colors, leaf_lws = [], [], []
    trunk_edges = []
    for u, v in G.edges():
        if u not in pos or v not in pos:
            continue  # safety: never crash on an unpositioned node
        d = G[u][v]
        p = edge_props.get((u, v), {"color": (0.5, 0.2, 0.2, 1), "w_norm": 0.3})
        if (u, v) in manifold_chain:
            is_trunk = True
        elif has_any_bundle:
            is_trunk = d.get('multiplicity', 1) >= 2
        else:
            # No bundles: trunk = significantly-thicker-than-median pipes
            is_trunk = d.get('radius', 1e-4) >= radius_trunk_thresh
        if is_trunk:
            trunk_edges.append((u, v, p))
        else:
            depth_frac = depths.get(u, 0) / max(max_depth, 1)
            depth_scale = 1.0 - depth_frac * 0.7
            # Power-law linewidth: compresses dynamic range so thin leaves stay visible
            lw = (np.sqrt(max(p["w_norm"], 0.01)) * 1.4 + 0.15) * depth_scale
            leaf_segments.append([pos[u], pos[v]])
            leaf_lws.append(lw)
            leaf_colors.append(list(p["color"][:3]) + [0.75 - depth_frac * 0.4])

    if leaf_segments:
        ax.add_collection(LineCollection(leaf_segments, colors=leaf_colors, linewidths=leaf_lws))

    # ---- Pass 2: render trunk edges as data-space polygons ----
    max_rad = max((d.get('radius', 1e-4) for _, _, d in G.edges(data=True)), default=1.0)
    all_xy = np.array(list(pos.values()))
    x_range = float(all_xy[:, 0].max() - all_xy[:, 0].min())
    y_range = float(all_xy[:, 1].max() - all_xy[:, 1].min())
    short_axis = max(min(x_range, y_range), 1e-6)
    # Median TRUNK-edge length for scaling — leaf edges dominate if we use all.
    trunk_lens = [float(np.linalg.norm(np.array(pos[u]) - np.array(pos[v])))
                  for u, v, _ in trunk_edges if u in pos and v in pos]
    median_trunk = float(np.median(trunk_lens)) if trunk_lens else short_axis * 0.05
    base_w = min(median_trunk * 0.20, short_axis * 0.02)
    min_w = max(base_w * 0.12, short_axis * 0.0012)
    # Per-edge cap: no polygon wider than 18% of its own length (kills wedges
    # that twopi creates when sub-tree roots end up far across the figure)
    max_w_frac = 0.18

    def _trunk_end_width(node):
        if has_any_bundle:
            kids = [(node, c) for c in G.successors(node)
                    if G[node][c].get('multiplicity', 1) >= 2]
        else:
            kids = [(node, c) for c in G.successors(node)
                    if G[node][c].get('radius', 1e-4) >= radius_trunk_thresh]
        if not kids:
            return None
        ws = [max(base_w * edge_props[e]["w_norm"], min_w)
              for e in kids if e in edge_props]
        return float(np.max(ws)) if ws else None

    # For a single-chain manifold trunk, use one uniform generous width for the
    # whole stem (a fixed fraction of figure size), so it reads as a clean
    # artery rather than a tapering thread. Computed once here.
    manifold_w = short_axis * 0.012 if manifold_chain else None

    # Collect any long-spanning trunk edges that should render as lines (not polygons)
    long_trunk_segs, long_trunk_lws, long_trunk_colors = [], [], []

    for u, v, p in trunk_edges:
        p0 = np.array(pos[u], dtype=float)
        p1 = np.array(pos[v], dtype=float)
        L = np.linalg.norm(p1 - p0)
        if L < 1e-9:
            continue

        # Manifold stem: uniform width, no taper, always a polygon (even if long).
        if manifold_w is not None and (u, v) in manifold_chain:
            w = manifold_w
            child_w = manifold_w
        else:
            # Anomalously long trunk edges (twopi cross-figure spans) → render as
            # thin line instead of polygon. Polygons stacked at these long parallel
            # paths form ugly wedges that don't represent the actual topology.
            if L > median_trunk * 5:
                line_w_pts = (3.0 + 4.0 * p["w_norm"]) * (min(fig_w, fig_h) / 14.0)
                long_trunk_segs.append([pos[u], pos[v]])
                long_trunk_lws.append(line_w_pts)
                long_trunk_colors.append(list(cmap(0.8)[:3]) + [0.85])
                continue

            # Width capped both ways: floor at min_w, ceiling at max_w_frac * L
            w = max(min(base_w * p["w_norm"], L * max_w_frac), min_w)
            ew = _trunk_end_width(v)
            child_w = ew if ew is not None else w * 0.6
            child_w = min(child_w, L * max_w_frac)

        diff = p1 - p0
        perp = np.array([-diff[1], diff[0]]) / max(L, 1e-12)
        v0 = p0 + perp * w / 2
        v1 = p1 + perp * child_w / 2
        v2 = p1 - perp * child_w / 2
        v3 = p0 - perp * w / 2

        trunk_color = cmap(0.8)[:3]
        shadow_rgb = np.clip(np.array(trunk_color) * 0.45, 0, 1)
        sh = np.array([0, -base_w * 0.15])
        ax.add_patch(plt.Polygon([v0 + sh, v1 + sh, v2 + sh, v3 + sh],
                                 closed=True, fc=shadow_rgb, ec='none',
                                 alpha=0.45, zorder=1))
        ax.add_patch(plt.Polygon([v0, v1, v2, v3], closed=True,
                                 fc=trunk_color, ec='none', alpha=0.92, zorder=2))

    if long_trunk_segs:
        ax.add_collection(LineCollection(long_trunk_segs, colors=long_trunk_colors,
                                         linewidths=long_trunk_lws, zorder=2))

    # Inlet marker — use scatter so it stays circular regardless of aspect stretch.
    # Size scales with figure height (in points). 0.025 of fig_h diameter feels right.
    inlet_pt_diam = fig_h * 0.025 * 72  # convert inches → points
    ax.scatter(*pos[inlet], s=(inlet_pt_diam * 1.6) ** 2,
               c=CONFIG["inlet_color"], alpha=0.20, edgecolors='none', zorder=4)
    ax.scatter(*pos[inlet], s=inlet_pt_diam ** 2,
               c=CONFIG["inlet_color"], alpha=0.95, edgecolors='none', zorder=5)

    valid_out = [n for n in outlet_ids if n in G]
    draw_title(ax, use_flow, topology)
    draw_legend(ax, cmap, len(valid_out), use_flow, topology)
    if use_flow:
        _draw_colorbar(fig, ax, cmap, norm)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight", facecolor=CONFIG["bg_color"])
    print(f"  Saved -> {output_path}")
    plt.close(fig)


def render_detailed(G, pos, inlet, outlet_ids, edge_props, cmap, norm, depths,
                    output_path, dpi, use_flow, topology):
    print(f"  Detailed vasculature render ({G.number_of_nodes()} nodes)...")
    fig_w, fig_h, extent, data_span = auto_figure(pos)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), facecolor=CONFIG["bg_color"])
    ax.set_facecolor(CONFIG["bg_color"])

    n_edges = G.number_of_edges()
    # Scale thickness with edge count, but less aggressively + with a floor
    # so trunk bundles stay visible at medium scale (~5k edges)
    auto_thick = CONFIG["vessel_thickness"] * max(0.25, min(1.0, (200 / max(n_edges, 1)) ** 0.35))
    base_unit = data_span * auto_thick
    auto_curv = CONFIG["curvature"] * min(1.0, 300 / max(n_edges, 1))
    draw_background(ax, extent)

    rng = np.random.default_rng(42)
    curve_signs = {(u, v): (1 if rng.random() > 0.5 else -1) for u, v in G.edges()}

    def _draw_poly(curve, normals, widths, color, alpha, z):
        half = widths / 2.0
        verts = np.concatenate([curve + normals * half.reshape(-1, 1),
                                (curve - normals * half.reshape(-1, 1))[::-1]])
        ax.add_patch(plt.Polygon(verts, closed=True, fc=color, ec="none", alpha=alpha, zorder=z))

    def get_w_end(v):
        """End-width of a segment terminating at v.

        Uses MAX of child widths so trunk-continuation segments stay roughly
        uniform thickness (the trunk's biggest child is its own continuation).
        Mean would average bundle continuations with small orphan taps, producing
        long taper-wedges in the middle of the trunk. Returns None for leaves
        (which then taper to a point)."""
        kids = list(G.out_edges(v))
        if not kids:
            return None
        def w_of(e):
            u_, v_ = e
            if G[u_][v_].get('multiplicity', 1) >= 2:
                return base_unit * max(edge_props[e]["w_norm"], 0.1)
            else:
                return base_unit * (edge_props[e]["w_norm"] * 0.7 + 0.3)
        vals = [w_of(e) for e in kids if e in edge_props]
        return float(np.max(vals)) if vals else None

    orig_curv = CONFIG["curvature"]
    CONFIG["curvature"] = auto_curv
    leaf_tip = base_unit * CONFIG["leaf_taper_factor"]

    def _edge_width(u, v, props):
        """Compute display width for an edge.
        Bundles use w_norm directly with a small floor — preserves the physical
        cross-section ratio so trunks taper visibly. Single edges keep the older
        formula with a higher floor so individual leaves stay visible."""
        if G[u][v].get('multiplicity', 1) >= 2:
            return base_unit * max(props["w_norm"], 0.1)
        else:
            return base_unit * (props["w_norm"] * 0.7 + 0.3)

    for (u, v), props in edge_props.items():
        w = _edge_width(u, v, props)
        cw = get_w_end(v)
        if cw is not None:
            w_end = cw * 1.05
        else:
            w_end = leaf_tip if CONFIG["taper_leaves_to_point"] else max(w * 0.65, base_unit * 0.12)

        p0 = np.array(pos[u], dtype=float)
        p1 = np.array(pos[v], dtype=float)
        L = np.linalg.norm(p1 - p0)
        if L < 1e-6: continue
        n_pts = max(20, int(L / max(base_unit, 1e-12) * 2))
        ctrl = make_ctrl_point(p0, p1, CONFIG["curvature"], curve_signs[(u, v)])
        curve = bezier_curve(p0, p1, ctrl, n_pts)
        normals = bezier_normals(p0, p1, ctrl, n_pts)
        widths = w + (w_end - w) * np.linspace(0, 1, n_pts)
        rgb = np.array(props["color"][:3])

        if CONFIG["glow_enabled"]:
            for i in range(CONFIG["glow_layers"], 0, -1):
                frac = i / CONFIG["glow_layers"]
                _draw_poly(curve, normals,
                           np.full(n_pts, ((w + w_end) / 2) * CONFIG["glow_expand"] * frac),
                           rgb, CONFIG["glow_alpha"] * (1.0 - frac * 0.4), 0)
        _draw_poly(curve, normals, widths * CONFIG["shadow_expand"],
                   np.clip(rgb * CONFIG["shadow_darken"], 0, 1),
                   CONFIG["edge_alpha"] * 0.5, 1)
        _draw_poly(curve, normals, widths, rgb, CONFIG["edge_alpha"], 2)
        hl_w = widths * CONFIG["highlight_width"]
        hl_curve = curve + normals * (widths * CONFIG["highlight_offset"]).reshape(-1, 1)
        _draw_poly(hl_curve, normals, hl_w, (1.0, 0.95, 0.9),
                   CONFIG["highlight_brightness"], 3)

    CONFIG["curvature"] = orig_curv

    ix, iy = pos[inlet]
    inlet_r = base_unit * CONFIG["inlet_size_mult"] * 1.5
    ax.add_patch(Circle((ix, iy), inlet_r * 1.3, fc=CONFIG["inlet_color"], alpha=0.15, zorder=2))
    ax.add_patch(Circle((ix, iy), inlet_r, fc=CONFIG["inlet_color"], alpha=0.95, zorder=4))
    ax.add_patch(Circle((ix - inlet_r * 0.2, iy + inlet_r * 0.2), inlet_r * 0.35,
                        fc=(1, 0.9, 0.9), alpha=0.6, zorder=5))

    draw_title(ax, use_flow, topology)
    valid_out = [n for n in outlet_ids if n in G]
    draw_legend(ax, cmap, len(valid_out), use_flow, topology)
    if use_flow: _draw_colorbar(fig, ax, cmap, norm)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.axis("off"); fig.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight", facecolor=CONFIG["bg_color"])
    print(f"  Saved -> {output_path}")
    plt.close(fig)


def print_flow_stats(G, flows, inlet, outlet_ids):
    edge_flows = [flows.get((u, v), 0.0) for u, v in G.edges()]
    if not edge_flows or max(edge_flows) == 0: return
    arr = np.array(edge_flows); nz = arr[arr > 0]
    if len(nz) == 0: return
    print(f"    Max flow: {arr.max():.4e}  Min(>0): {nz.min():.4e}  Ratio: {arr.max()/nz.min():.1f}x")
    out_flows = []
    for n in outlet_ids:
        if n in G:
            for pred in G.predecessors(n):
                f = flows.get((pred, n), 0.0)
                if f > 0:
                    out_flows.append(f); break
    if out_flows:
        oa = np.array(out_flows)
        cv = oa.std() / oa.mean() if oa.mean() > 0 else 0
        q = "(excellent)" if cv < 0.05 else "(good)" if cv < 0.1 else "(poor)"
        print(f"    Outlet CV: {cv:.4f} {q}")


# ----- PROGRAMMATIC API -----
def run(light=True, flow=False, log_scale=False, topology=None, layout=None,
        cmap="Reds", no_legend=False, no_title=False, no_glow=False,
        no_gradient=False, output=None, dpi=300):
    CONFIG.update(THEMES["light"] if light else THEMES["dark"])
    CONFIG["edge_cmap"] = cmap
    CONFIG["no_legend"] = no_legend
    CONFIG["no_title"] = no_title
    if no_glow: CONFIG["glow_enabled"] = False
    if no_gradient: CONFIG["bg_gradient_enabled"] = False

    raw = load_raw_connections(CONFIG["connections_file"])
    dims = load_dimensions(CONFIG["dimensions_file"])
    G = build_graph(raw, dims)
    flows = load_flow_rates(CONFIG["flow_file"]) if flow else {}
    outlet_ids = load_outlets(CONFIG["outlets_file"])
    inlet = detect_inlet(G)
    n = G.number_of_nodes()
    topo = topology or detect_topology(G)
    edge_props, cmap_obj, norm_obj, depths = compute_edge_properties(
        G, inlet, flows, cmap, flow, log_scale)
    pos = compute_layout(G, topo, layout_override=layout)
    out = output or CONFIG["output_static"]

    if topo == "lattice":
        render_simple(G, pos, inlet, outlet_ids, edge_props, cmap_obj, norm_obj, depths,
                      out, dpi, flow, topo)
    elif n > CONFIG["max_detailed_nodes"]:
        render_fast(G, pos, inlet, outlet_ids, edge_props, cmap_obj, norm_obj, depths,
                    out, dpi, flow, topo)
    else:
        render_detailed(G, pos, inlet, outlet_ids, edge_props, cmap_obj, norm_obj, depths,
                        out, dpi, flow, topo)


# ----- MAIN -----
def main():
    parser = argparse.ArgumentParser(description="Unified Reactor Network Visualizer")
    parser.add_argument("--light", action="store_true")
    parser.add_argument("--flow", action="store_true")
    parser.add_argument("--log-scale", action="store_true")
    parser.add_argument("--organic", action="store_true")
    parser.add_argument("--topology", type=str, default=None, choices=["binary", "mst", "lattice"])
    parser.add_argument("--layout", type=str, default=None,
                        help="Force layout: dot, sfdp, neato, twopi, manifold, grid, bfs")
    parser.add_argument("--cmap", type=str, default=CONFIG["edge_cmap"])
    parser.add_argument("--dpi", type=int, default=CONFIG["dpi"])
    parser.add_argument("--output", type=str, default=None)
    parser.add_argument("--no-legend", action="store_true")
    parser.add_argument("--no-title", action="store_true")
    parser.add_argument("--no-glow", action="store_true")
    parser.add_argument("--no-gradient", action="store_true")
    parser.add_argument("--no-leaf-taper", action="store_true")
    args = parser.parse_args()

    CONFIG.update(THEMES["light"] if args.light else THEMES["dark"])
    CONFIG["edge_cmap"] = args.cmap
    CONFIG["no_legend"] = args.no_legend
    CONFIG["no_title"] = args.no_title
    if args.no_glow: CONFIG["glow_enabled"] = False
    if args.no_gradient: CONFIG["bg_gradient_enabled"] = False
    if args.no_leaf_taper: CONFIG["taper_leaves_to_point"] = False

    print("=" * 55)
    print("  Unified Reactor Network Visualizer")
    print("=" * 55)

    print("\n[1/5] Loading data...")
    raw = load_raw_connections(CONFIG["connections_file"])
    dims = load_dimensions(CONFIG["dimensions_file"])
    print(f"  Raw edges: {len(raw)}, dims: {len(dims)}")

    print("\n[2/5] Building graph...")
    G = build_graph(raw, dims)
    flows = load_flow_rates(CONFIG["flow_file"]) if args.flow else {}
    outlet_ids = load_outlets(CONFIG["outlets_file"])
    inlet = detect_inlet(G)
    n = G.number_of_nodes()
    e = G.number_of_edges()
    print(f"  Final graph: {n} nodes, {e} edges, inlet={inlet}")

    print("\n[3/5] Detecting topology...")
    topology = args.topology or detect_topology(G)
    print(f"  Topology: {topology}")
    if G.graph.get('has_bundles', False):
        print(f"  Trunk shape: {detect_trunk_shape(G, inlet)}")

    print("\n[4/5] Computing edge properties...")
    edge_props, cmap_obj, norm_obj, depths = compute_edge_properties(
        G, inlet, flows, args.cmap, args.flow, args.log_scale)
    if args.flow and flows:
        print_flow_stats(G, flows, inlet, outlet_ids)

    print("\n[5/5] Layout + render...")
    pos = compute_layout(G, topology, layout_override=args.layout, organic=args.organic)
    out = args.output or CONFIG["output_static"]

    if topology == "lattice":
        render_simple(G, pos, inlet, outlet_ids, edge_props, cmap_obj, norm_obj, depths,
                      out, args.dpi, args.flow, topology)
    elif n > CONFIG["max_detailed_nodes"]:
        render_fast(G, pos, inlet, outlet_ids, edge_props, cmap_obj, norm_obj, depths,
                    out, args.dpi, args.flow, topology)
    else:
        render_detailed(G, pos, inlet, outlet_ids, edge_props, cmap_obj, norm_obj, depths,
                        out, args.dpi, args.flow, topology)

    valid_out = [o for o in outlet_ids if o in G]
    print(f"\n  Summary: {n} nodes, {e} edges, {len(valid_out)} outlets")
    print(f"  Topology: {topology}, output: {out}")
    print("Done.")


if __name__ == "__main__":
    main()