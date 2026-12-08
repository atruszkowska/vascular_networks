import networkx as nx
import matplotlib.pyplot as plt

def visualize_network():
    # --- CONFIGURATION ---
    # Set True for the "Neo4j" organic clusters
    # Set False for the engineering "Left-to-Right" flow view
    USE_ORGANIC_LAYOUT = False 
    
    # File Paths
    files = {
        'con': 'pipe_connections.txt',
        'dim': 'pipe_dimensions.txt', # Used for line thickness (geometry only)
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
                    u, v = int(parts[0]), int(parts[1])
                    eid = int(parts[2]) if len(parts) > 2 else -1
                    G.add_edge(u, v, id=eid)
    except FileNotFoundError:
        print("Error: Run the C++ code to generate 'pipe_connections.txt'.")
        return

    # 2. Load Dimensions (for Structural Thickness)
    # We map Edge ID -> Radius to show which pipes are wide vs narrow
    edge_widths = []
    default_width = 1.0
    
    try:
        dims = {}
        max_rad = 1e-9
        with open(files['dim'], 'r') as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    eid = int(parts[0])
                    radius = float(parts[1])
                    dims[eid] = radius
                    max_rad = max(max_rad, radius)
        
        # Assign widths
        for u, v, data in G.edges(data=True):
            eid = data.get('id', -1)
            if eid in dims:
                # Scale thickness: Thicker pipes = Wider lines
                width = 0.3 + (dims[eid] / max_rad) * 2.5
                edge_widths.append(width)
            else:
                edge_widths.append(default_width)
                
    except FileNotFoundError:
        print("Warning: Dimensions file not found. Using uniform width.")
        edge_widths = [0.8] * G.number_of_edges()

    # 3. Compute Layout
    print(f"Computing Layout for {G.number_of_nodes()} nodes...")
    if USE_ORGANIC_LAYOUT:
        # Kamada-Kawai gives that beautiful "clustered" look
        # Warning: Can be slow for >10k nodes
        pos = nx.kamada_kawai_layout(G)
    else:
        # Hierarchical Flow (Inlet -> Outlet)
        try:
            layers = dict(nx.shortest_path_length(G, source=0))
            nx.set_node_attributes(G, layers, 'subset')
            pos = nx.multipartite_layout(G, subset_key='subset', align='horizontal')
        except:
            pos = nx.spring_layout(G)

    # 4. Drawing (The "Beautiful" Part)
    plt.figure(figsize=(16, 10), facecolor='#1a1a1a') # Dark Background
    ax = plt.gca()
    ax.set_facecolor('#1a1a1a')

    # Draw Edges (Cyan/White style, semi-transparent for density)
    nx.draw_networkx_edges(
        G, pos, 
        edge_color='#00eaff', # Cyan "Tron" look
        alpha=0.4,        
        width=edge_widths, 
        arrows=False          # Clean look
    )
    
    # Draw Nodes (Only Inlet/Outlets to reduce noise)
    outlet_ids = set()
    try:
        with open(files['out']) as f:
            outlet_ids = set(int(x) for x in f.read().split())
    except: pass

    # Inlet: Neon Green
    nx.draw_networkx_nodes(G, pos, nodelist=[0], node_color='#00FF00', node_size=150, label='Inlet')
    
    # Outlets: Neon Red (only if they exist)
    valid_outlets = [n for n in outlet_ids if n in G]
    if valid_outlets:
        nx.draw_networkx_nodes(G, pos, nodelist=valid_outlets, node_color='#FF0055', node_size=30, label='Outlets')

    # 5. Final Polish
    plt.title("Reactor Topology: Structural Overview", color='white', fontsize=18, pad=20)
    
    # Legend with dark background support
    leg = plt.legend(facecolor='#1a1a1a', edgecolor='white', loc='upper left')
    for text in leg.get_texts():
        text.set_color("white")
        
    plt.axis('off')
    plt.tight_layout()
    
    output_name = "reactor_structure_pro.png"
    plt.savefig(output_name, dpi=300, bbox_inches='tight', facecolor='#1a1a1a')
    print(f"Graph saved as {output_name}")
    plt.show()

if __name__ == "__main__":
    visualize_network()