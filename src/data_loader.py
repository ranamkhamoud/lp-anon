import networkx as nx
import os


def load_graph(filepath, nodetype=int, ensure_undirected=True, delimiter=None, 
               comments='#', use_largest_cc=True):
    # check if file exists
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Dataset file not found: {filepath}")
    
    # read edgelist file into a networkx graph
    try:
        G = nx.read_edgelist(
            filepath,
            nodetype=nodetype,
            create_using=nx.Graph() if ensure_undirected else nx.DiGraph(),
            delimiter=delimiter,
            comments=comments
        )
    except Exception as e:
        raise ValueError(f"Error loading graph from {filepath}: {str(e)}")
    
    # make sure graph is undirected
    if ensure_undirected and G.is_directed():
        G = G.to_undirected()
    
    # keep only the largest connected component if graph is disconnected
    # if use_largest_cc and not nx.is_connected(G):
    #     components = list(nx.connected_components(G))
    #     largest = max(components, key=len)
    #     G = G.subgraph(largest).copy()
    
    return G
