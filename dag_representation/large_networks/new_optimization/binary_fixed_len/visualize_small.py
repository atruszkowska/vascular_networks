import networkx as nx
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np

mpl.rcParams['svg.fonttype'] = 'none'
mpl.rcParams['font.family'] = 'DejaVu Sans'

# ---- LOAD GRAPH ----
G = nx.Graph()

for line in open("pipe_connections.txt"):
    parts = line.split()
    if len(parts) >= 2:
        u, v = int(parts[0]), int(parts[1])
        eid = int(parts[2]) if len(parts) > 2 else -1
        G.add_edge(u, v, id=eid)

# ---- LOAD GEOMETRY ----
radius = {}
length = {}

for line in open("pipe_dimensions.txt"):
    parts = line.split()
    if len(parts) >= 3:
        eid = int(parts[0])
        radius[eid] = float(parts[1])
        length[eid] = float(parts[-1])

# ---- EDGE WEIGHTS (THIS IS THE KEY PART) ----
# we bias layout so that:
# - short pipes pull nodes closer
# - long pipes push clusters apart
for u, v, data in G.edges(data=True):
    eid = data.get('id', -1)
    L = length.get(eid, 1.0)

    # inverse length = stronger attraction
    data['weight'] = 1.0 / (1.0 + L)

# ---- LAYOUT ----
pos = nx.spring_layout(
    G,
    weight='weight',
    k=0.15,            # cluster tightness (tune this)
    iterations=100,
    seed=42
)

# ---- EDGE WIDTHS (radius) ----
max_rad = max(radius.values()) if radius else 1.0

widths = []
for u, v, data in G.edges(data=True):
    eid = data.get('id', -1)
    r = radius.get(eid, 1.0)
    widths.append(0.3 + 2.5 * (r / max_rad))

# ---- OPTIONAL: color by length (subtle grayscale) ----
colors = []
max_len = max(length.values()) if length else 1.0

for u, v, data in G.edges(data=True):
    eid = data.get('id', -1)
    L = length.get(eid, 1.0)
    t = L / max_len
    gray = 0.2 + 0.6 * (1 - t)
    colors.append((gray, gray, gray))

# ---- PLOT ----
plt.figure(figsize=(10, 10))
ax = plt.gca()
ax.set_facecolor('white')

nx.draw_networkx_edges(
    G,
    pos,
    width=widths,
    edge_color=colors,
    alpha=0.6
)

# ---- IMPORTANT: do NOT draw nodes ----
# they clutter everything at your scale

plt.axis('off')
plt.tight_layout()

plt.savefig("network_clusters.svg", format='svg', bbox_inches='tight')
plt.show()
