import networkx as nx
import matplotlib.pyplot as plt
import numpy as np

def visualize_vascular_network(spread_factor=1.5, use_curves=True):
    # --- CONFIGURATION ---
    files = {
        'con': 'pipe_connections.txt',
        'dim': 'pipe_dimensions.txt',
        'out': 'outlet_vertex_id.txt'
    }

    print("Loading Network Geometry...")
    G = nx.DiGraph()

    # 1. Load Connections
    try:
        with open(files['con'], 'r') as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    u, v, eid = int(parts[0]), int(parts[1]), int(parts[2])
                    G.add_edge(u, v, id=eid)
    except Exception as e:
        print(f"Error loading connections: {e}")
        return

    # 2. Load Dimensions (Radius and Length)
    edge_attrs = {}
    try:
        with open(files['dim'], 'r') as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    eid = int(parts[0])
                    radius = float(parts[1])
                    # If length isn't in column 3, we use a default or calculate it
                    length = float(parts[2]) if len(parts) > 2 else 1.0 
                    edge_attrs[eid] = {'radius': radius, 'length': length}
    except Exception as e:
        print(f"Warning: Dimensions file error: {e}. Using defaults.")

    # Apply attributes to edges
    for u, v, data in G.edges(data=True):
        attr = edge_attrs.get(data['id'], {'radius': 0.5, 'length': 1.0})
        G[u][v]['radius'] = attr['radius']
        G[u][v]['length'] = attr['length']

    # 3. Compute Layout (Preserving Lengths)
    print("Computing organic 2D spread...")
    # Kamada-Kawai attempts to make Euclidean distance ~ Path distance (Length)
    # This is the gold standard for "preserved lengths" in 2D
    path_lengths = dict(nx.all_pairs_dijkstra_path_length(G, weight='length'))
    pos = nx.kamada_kawai_layout(G, dist=path_lengths, scale=spread_factor)

    # 4. Render with Vascular Style
    plt.figure(figsize=(12, 12), facecolor='#0a0a0a')
    ax = plt.gca()
    ax.set_facecolor('#0a0a0a')

    # Get max radius for normalization
    radii = [d['radius'] for u, v, d in G.edges(data=True)]
    max_rad = max(radii) if radii else 1.0

    # Draw Edges one by one for gradient effect
    for u, v, data in G.edges(data=True):
        rad = data['radius']
        norm_rad = rad / max_rad
        
        # Color: Large vessels = Crimson, Small = Salmon/Pink
        edge_color = plt.cm.Reds(0.4 + 0.6 * norm_rad)
        
        nx.draw_networkx_edges(
            G, pos, 
            edgelist=[(u, v)],
            edge_color=[edge_color],
            width=rad * 5, # Adjust multiplier for visual thickness
            alpha=0.7,
            arrows=False,
            connectionstyle=f"arc3,rad={0.1 if use_curves else 0}"
        )

    # 5. Highlight Inlet and Outlets
    try:
        with open(files['out']) as f:
            outlets = [int(x) for x in f.read().split() if int(x) in G]
        nx.draw_networkx_nodes(G, pos, nodelist=outlets, node_color='#ff00ff', node_size=30, label='Outlets')
    except: pass

    nx.draw_networkx_nodes(G, pos, nodelist=[0], node_color='#00ff00', node_size=120, label='Inlet (Heart/Pump)')

    plt.title("Artificial Vascular Network: Physical Topology", color='white', fontsize=16)
    plt.legend(facecolor='#1a1a1a', labelcolor='white')
    plt.axis('off')
    plt.tight_layout()
    plt.savefig("vascular_network_viz.png", dpi=300, facecolor='#0a0a0a')
    print("Visualization saved to vascular_network_viz.png")

if __name__ == "__main__":
    # spread_factor: Increase to 2.0+ for more "air" between branches
    visualize_vascular_network(spread_factor=2.0)
