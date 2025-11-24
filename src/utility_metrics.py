import networkx as nx
import random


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
            try:
                # Approximate diameter 
                diameter = nx.approximation.diameter(target_graph)
            except:
                diameter = -1
            
            try:
                # Approximate average distance by sampling node pairs
                nodes_list = list(target_graph.nodes())
                n = len(nodes_list)
                max_pairs = n * (n - 1) // 2
                sample_size = min(1000, max(100, int(0.1 * max_pairs)))
                
                if n > 1:
                    total_distance = 0
                    count = 0
                    sampled_pairs = set()
                    
                    while count < sample_size and len(sampled_pairs) < max_pairs:
                        node1 = random.choice(nodes_list)
                        node2 = random.choice(nodes_list)
                        if node1 != node2:
                            pair = tuple(sorted([node1, node2]))
                            if pair not in sampled_pairs:
                                sampled_pairs.add(pair)
                                try:
                                    path_length = nx.shortest_path_length(target_graph, node1, node2)
                                    total_distance += path_length
                                    count += 1
                                except nx.NetworkXNoPath:
                                    pass
                    
                    if count > 0:
                        avg_distance = total_distance / count
                    else:
                        avg_distance = -1
                else:
                    avg_distance = 0
            except:
                avg_distance = -1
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


