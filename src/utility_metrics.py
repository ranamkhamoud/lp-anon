import networkx as nx


def compute_utility_metrics(G):
    num_nodes = nx.number_of_nodes(G)
    num_edges = nx.number_of_edges(G)
    
    if num_nodes > 0:
        degrees = dict(G.degree())
        avg_degree = sum(degrees.values()) / num_nodes
    else:
        avg_degree = 0
    
    if num_nodes > 0:
        clustering_coeff = nx.average_clustering(G)
    else:
        clustering_coeff = 0
    
    if num_nodes > 0:
        if nx.is_connected(G):
            lcc_size = num_nodes
            lcc_frac = 1.0
            target_graph = G
        else:
            largest_cc = max(nx.connected_components(G), key=len)
            target_graph = G.subgraph(largest_cc)
            lcc_size = nx.number_of_nodes(target_graph)
            lcc_frac = lcc_size / num_nodes
        
        if lcc_size > 0:
            # try:
            #     diameter = nx.diameter(target_graph)
            # except:
                diameter = -1
                avg_distance = -1

            
            # try:
            #     avg_distance = nx.average_shortest_path_length(target_graph)
            # except:
            #     avg_distance = -1
        else:
            diameter = -1
            avg_distance = -1
    else:
        lcc_size = 0
        lcc_frac = 0
        diameter = -1
        avg_distance = -1
    
    return {
        'num_nodes': num_nodes,
        'num_edges': num_edges,
        'avg_degree': avg_degree,
        'clustering_coeff': clustering_coeff,
        'lcc_size': lcc_size,
        'lcc_fraction': lcc_frac,
        'diameter': diameter,
        'avg_distance': avg_distance
    }


def compute_anonymity_distribution(anonymity_levels, k):

    distribution = {}
    
    for level in anonymity_levels.values():
        distribution[level] = distribution.get(level, 0) + 1
    
    total_nodes = len(anonymity_levels)
    unique_nodes = sum(1 for level in anonymity_levels.values() if level < k)
    anonymous_nodes = total_nodes - unique_nodes
    
    if total_nodes > 0:
        k_anonymous_fraction = anonymous_nodes / total_nodes
    else:
        k_anonymous_fraction = 0
    
    return {
        'distribution': distribution,
        'total_nodes': total_nodes,
        'unique_nodes': unique_nodes,
        'anonymous_nodes': anonymous_nodes,
        'k_anonymous_fraction': k_anonymous_fraction
    }


