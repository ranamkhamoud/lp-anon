import networkx as nx


def load_enron(ensure_undirected=True):
    G = nx.read_edgelist(
        'datasets/naive_anonymized_enron_email_graph.edgelist',
        nodetype=int,
        create_using=nx.Graph()
    )
    
    if ensure_undirected and G.is_directed():
        G = G.to_undirected()

    if not nx.is_connected(G):
        components = list(nx.connected_components(G))
        largest = max(components, key=len)
        G = G.subgraph(largest).copy()
    
    return G
