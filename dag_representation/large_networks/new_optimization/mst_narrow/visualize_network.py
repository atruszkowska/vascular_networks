import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np

def visualize_large_vasculature(min_vessel_width=0.5, spread=1.5):
    # --- DATA LOADING ---
    G = nx.DiGraph()
    try:
        # Using fast loading for large datasets
        edges = np.loadtxt('pipe_connections.txt', dtype=int)
        dims = np.loadtxt('pipe_dimensions.txt') # ID, Radius, Length
        
        # Build graph
        G.add_edges_from(edges[:, :2])
        
        # Map dimensions to a dictionary for fast lookup
        # dims[:, 0] is ID, [:, 1] is Radius, [:, 2] is Length
        rad_map = dict(zip(dims[:, 0].astype(int), dims[:, 1]))
        len_map = dict(zip(dims[:, 0].astype(int), dims[:, 2]))
        
        with open('outlet_vertex_id.txt', 'r') as f:
            outlets = [int(x) for x in f.read().split()]
    except Exception as e:
        print(f"Error loading data: {e}")
        return

    # --- EFFICIENT LAYOUT ---
    print(f"Calculating layout for {len(G.edges)} edges... (this may take a minute for 30k+)")
    # For large networks, we use a distance-weighted spring layout
    # which is faster than Kamada-Kawai for very large N.
    pos = nx.spring_layout(G, weight=None, k=spread/np.sqrt(len(G)), iterations=50)

    # --- PREPARE RENDERING DATA ---
    lines = []
    widths = []
    colors = []
    
    max_rad = max(rad_map.values())
    
    for i, (u, v) in enumerate(G.edges()):
        # Retrieve original pipe ID if stored, else use index
        eid = G[u][v].get('id', i) 
        rad = rad_map.get(eid, 0.1)
        
        # 1. Coordinates
        lines.append([pos[u], pos[v]])
        
        # 2. Non-linear width scaling (The "Visibility" Fix)
        # We use sqrt to boost the visibility of small radii
        w = (np.sqrt(rad / max_rad) * 5) + min_vessel_width
        widths.append(w)
        
        # 3. Color Gradient (Oxblood to Soft Rose)
        color_val = 0.2 + (0.8 * (rad / max_rad))
        colors.append(plt.cm.Reds(color_val))

    # --- PLOTTING ---
    fig, ax = plt.subplots(figsize=(14, 12), facecolor='#FDFBF7')
    ax.set_facecolor('#FDFBF7')

    # Use LineCollection for high-performance drawing
    lc = LineCollection(lines, linewidths=widths, colors=colors, alpha=0.7, capstyle='round')
    ax.add_collection(lc)

    # Draw Nodes (Only the Source and Outlets)
    # Source (Node 0)
    if 0 in pos:
        ax.scatter(*pos[0], color='#d35400', s=200, edgecolors='black', 
                   linewidth=1.5, label='Source (Inflow)', zorder=5)
        # Add a subtle glow/halo to the source
        ax.scatter(*pos[0], color='#e67e22', s=600, alpha=0.2, zorder=4)

    # Outlets (Optional: only draw if the network isn't too dense)
    if len(outlets) < 1000:
        outlet_pos = np.array([pos[n] for n in outlets if n in pos])
        if outlet_pos.size > 0:
            ax.scatter(outlet_pos[:,0], outlet_pos[:,1], color='#7f8c8d', 
                       s=10, alpha=0.4, label='Outlets', zorder=3)

    ax.set_title(f"Vascular Topology: {len(G.edges)} Vessels", 
                 fontsize=18, fontfamily='serif', pad=20)
    ax.legend(loc='lower right', frameon=True, facecolor='white')
    
    # Auto-scale view
    ax.autoscale()
    plt.axis('off')
    plt.tight_layout()
    plt.savefig("vascular_high_res.png", dpi=300)
    print("Render complete: vascular_high_res.png")

if __name__ == "__main__":
    visualize_large_vasculature()
