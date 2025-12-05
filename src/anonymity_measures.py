import networkx as nx


def get_d_neighborhood(G, node, d):
    # get all nodes within d hops of a node using BFS
    if d == 0:
        return {node}
    
    neighborhood = {node}
    current_level = {node}
    
    for hop in range(d):
        next_level = set()
        for n in current_level:
            next_level.update(G.neighbors(n))
        # only keep nodes we haven't seen yet
        current_level = next_level - neighborhood
        neighborhood.update(current_level)
    
    return neighborhood


def compute_dk_value(G, node, d):
    neighborhood = get_d_neighborhood(G, node, d)
    subgraph = G.subgraph(neighborhood)
    # weisfeiler-lehman hash for the subgraph structure to be replaced with Nauty hash
    can_hash = nx.weisfeiler_lehman_graph_hash(subgraph, node_attr=None)
    return can_hash


def dk_anonymity(G, d=1, k=2):    
    # step 1: compute hash for each node's d-neighborhood
    node_hashes = {}
    for node in G.nodes():
        can_hash = compute_dk_value(G, node, d)
        node_hashes[node] = can_hash
    
    # step 2: group nodes by their hash (same hash = same structure)
    equivalence_classes = {}
    for node, hash_val in node_hashes.items():
        if hash_val not in equivalence_classes:
            equivalence_classes[hash_val] = []
        equivalence_classes[hash_val].append(node)
    
    # step 3: anonymity level = size of the equivalence class
    anonymity_levels = {}
    for nodes in equivalence_classes.values():
        class_size = len(nodes)
        for node in nodes:
            anonymity_levels[node] = class_size
    
    return anonymity_levels


def vrq_measure(G, d=1):
    node_degree_distributions = {}
    
    for node in G.nodes():
        deg_dist = {}
        
        if d == 0:
            # just the node's degree
            degree = G.degree(node)
            deg_dist[degree] = 1
        else:
            # get nodes at exactly distance d 
            nodes_all = get_d_neighborhood(G, node, d)
            nodes_remove = get_d_neighborhood(G, node, d - 1)
            
            # count degrees of nodes at d
            for n in nodes_all:
                if n not in nodes_remove:
                    degree = G.degree(n)
                    if degree in deg_dist:
                        deg_dist[degree] += 1
                    else:
                        deg_dist[degree] = 1
        
        # convert to tuple so it can be used as dict key
        deg_dist_tuple = tuple(sorted(deg_dist.items()))
        node_degree_distributions[node] = deg_dist_tuple
    
    # group nodes with same degree distribution
    equivalence_classes = {}
    for node, deg_dist_tuple in node_degree_distributions.items():
        if deg_dist_tuple not in equivalence_classes:
            equivalence_classes[deg_dist_tuple] = []
        equivalence_classes[deg_dist_tuple].append(node)
    
    # return both the signature and equivalence class size for each node
    anonymity_levels = {}
    for deg_dist_tuple, nodes in equivalence_classes.items():
        class_size = len(nodes)
        for node in nodes:
            anonymity_levels[node] = (deg_dist_tuple, class_size)
    
    return anonymity_levels


def compute_anonymity_distribution(anonymity_levels):
    # count nodes at each anonymity level
    distribution = {}
    for level in anonymity_levels.values():
        if level in distribution:
            distribution[level] += 1
        else:
            distribution[level] = 1
    return distribution


def get_unique_nodes(G, anonymity_levels, k=2):
    # find nodes that have anonymity level < k = identifiable
    unique_nodes = set()
    for node in anonymity_levels:
        if anonymity_levels[node] < k:
            unique_nodes.add(node)
    return unique_nodes
