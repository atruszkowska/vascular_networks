import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

# --- Load connections ---
df = pd.read_csv("pipe_connections.txt", sep="\s+", header=None, names=["v1", "v2", "pipe_id"])

# --- Load outlet vertices (assumed one line, space-separated) ---
with open("outlet_vertex_id.txt") as f:
    outlet_nodes = list(map(int, f.read().split()))

# --- Create the graph ---
G = nx.Graph()
G.add_edges_from(zip(df["v1"], df["v2"]))

# --- Choose layout ---
# spring_layout looks best for presentations, though slower for very large graphs
pos = nx.spring_layout(G, seed=42, k=0.3)

# --- Define node colors ---
node_colors = [
    "#FFA500" if n in outlet_nodes else "#4A6FA5"  # orange for outlets, steel/navy blue for others
    for n in G.nodes()
]

# --- Draw ---
plt.figure(figsize=(10, 8))
nx.draw(
    G,
    pos,
    node_color=node_colors,
    node_size=25,
    edge_color="#2F3E5C",   # light navy edge
    width=0.6,
    alpha=0.85,
    with_labels=False
)

plt.axis("off")
plt.tight_layout()
plt.show()

