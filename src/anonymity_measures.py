import networkx as nx
from pynauty import Graph, certificate

def get_d_neighborhood(G, node, d):
    # gets all nodes within d hops from a given node
    if d == 0:
        return {node}
    
    neighborhood = {node}
    current_level = {node}
    
    # expand for d hops
    for hop in range(d):
        next_level = set()
        for n in current_level:
            next_level.update(G.neighbors(n))
        current_level = next_level - neighborhood
        neighborhood.update(current_level)
    
    return neighborhood


def nx_to_pynauty(nx_graph):
    # converts a networkx graph to pynauty format for canonical labeling
    nodes = list(nx_graph.nodes())
    n = len(nodes)

    node_to_idx = {}
    for idx, node in enumerate(nodes):
        node_to_idx[node] = idx
    
    adjacency_dict = {}
    for node in nodes:
        neighbors = list(nx_graph.neighbors(node))
        if neighbors:
            adjacency_dict[node_to_idx[node]] = [node_to_idx[nbr] for nbr in neighbors]
    
    return Graph(number_of_vertices=n, directed=False, adjacency_dict=adjacency_dict)


def node_rep(G, node, d):
    # simple representation of a node based on degree and neighborhood size
    deg = G.degree(node)
    neighborhood = get_d_neighborhood(G, node, d)
    return (deg, len(neighborhood))


def compute_dk_value(G, node, d):
    # computes the canonical certificate for a node's d-neighborhood
    neighborhood = get_d_neighborhood(G, node, d)
    subgraph = G.subgraph(neighborhood)
    pynauty_graph = nx_to_pynauty(subgraph)
    return certificate(pynauty_graph)


def compute_all_dk_values(G, d):
    # compute dk values for all nodes
    node_values = {}
    for node in G.nodes():
        node_values[node] = compute_dk_value(G, node, d)
    return node_values


def are_equivalent(G, v1, v2, d=1):
    # determine if two nodes have equivalent d-neighborhoods
    return compute_dk_value(G, v1, d) == compute_dk_value(G, v2, d)


def dk_anonymity(G, d=1, k=2):
    # computes d-k-anonymity levels for all nodes
    # returns dict mapping each node to its equivalence class size
    
    node_certs = {}
    for node in G.nodes():
        node_certs[node] = compute_dk_value(G, node, d)
    
    # group nodes by their certificate
    equivalence_classes = {}
    for node, cert in node_certs.items():
        if cert not in equivalence_classes:
            equivalence_classes[cert] = []
        equivalence_classes[cert].append(node)
    
    # assign anonymity level (class size) to each node
    anonymity_results = {}
    for nodes in equivalence_classes.values():
        class_size = len(nodes)
        for node in nodes:
            anonymity_results[node] = class_size
    
    return anonymity_results


def compute_equivalence_classes(G, d):
    # groups nodes into equivalence classes based on d-neighborhood structure
    node_certs = {}
    for node in G.nodes():
        node_certs[node] = compute_dk_value(G, node, d)
    
    cert_to_nodes = {}
    for node, cert in node_certs.items():
        if cert not in cert_to_nodes:
            cert_to_nodes[cert] = []
        cert_to_nodes[cert].append(node)
    
    return cert_to_nodes


def get_unique_nodes(anonymity_results, k=2):
    # returns set of nodes that are not k-anonymous
    unique_nodes = set()
    for node, level in anonymity_results.items():
        if level < k:
            unique_nodes.add(node)
    return unique_nodes


def get_vulnerable_nodes(cert_to_nodes, k):
    # returns list of nodes in equivalence classes smaller than k
    vulnerable = []
    for nodes in cert_to_nodes.values():
        if len(nodes) < k:
            vulnerable.extend(nodes)
    return vulnerable


def compute_vrq_value(G, node, d):
    # computes the degree distribution for nodes at distance d
    deg_dist = {}
    
    if d == 0:
        degree = G.degree(node)
        deg_dist[degree] = 1
    else:
        nodes_all = get_d_neighborhood(G, node, d)
        nodes_inner = get_d_neighborhood(G, node, d - 1)
        
        # count degree distribution of nodes at exactly distance d
        for n in nodes_all - nodes_inner:
            degree = G.degree(n)
            deg_dist[degree] = deg_dist.get(degree, 0) + 1
    
    return tuple(sorted(deg_dist.items()))


def are_equivalent_vrq(G, v1, v2, d=1):
    # determine if two nodes have equivalent vrq values
    return compute_vrq_value(G, v1, d) == compute_vrq_value(G, v2, d)


def vrq_measure(G, d=1):
    # computes vrq anonymity for all nodes
    # returns dict mapping each node to (degree_distribution, class_size)
    
    node_values = {}
    for node in G.nodes():
        node_values[node] = compute_vrq_value(G, node, d)
    
    # group nodes by their degree distribution
    equivalence_classes = {}
    for node, deg_dist in node_values.items():
        if deg_dist not in equivalence_classes:
            equivalence_classes[deg_dist] = []
        equivalence_classes[deg_dist].append(node)
    
    # assign anonymity level to each node
    anonymity_results = {}
    for deg_dist, nodes in equivalence_classes.items():
        class_size = len(nodes)
        for node in nodes:
            anonymity_results[node] = (deg_dist, class_size)
    
    return anonymity_results
