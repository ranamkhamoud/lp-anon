import networkx as nx
from src.anonymity_measures import get_unique_nodes


def compute_utility_metrics(G):
    
    num_nodes = nx.number_of_nodes(G)
    num_edges = nx.number_of_edges(G)
    
    # compute average degree
    if num_nodes > 0:
        degrees = dict(G.degree())
        avg_degree = sum(degrees.values()) / num_nodes
    else:
        avg_degree = 0
    
    # compute clustering coefficient
    if num_nodes > 0:
        clustering_coeff = nx.average_clustering(G)
    else:
        clustering_coeff = 0
    
    # compute largest connected component stats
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
        
        # compute diameter (longest shortest path)
        try:
            diameter = nx.approximation.diameter(target_graph)
        except:
            diameter = -1
        
        # compute average shortest path length
        avg_path_length = nx.average_shortest_path_length(target_graph)
    else:
        lcc_size = 0
        lcc_frac = 0
        diameter = -1
        avg_path_length = 0
    
    return {
        'num_nodes': num_nodes,
        'num_edges': num_edges,
        'avg_degree': avg_degree,
        'clustering_coeff': clustering_coeff,
        'lcc_size': lcc_size,
        'lcc_fraction': lcc_frac,
        'diameter': diameter,
        'avg_path_length': avg_path_length
    }


def compute_anonymity_distribution(anonymity_results, k):
    # computes statistics about anonymity distribution
    distribution = {}
    for result in anonymity_results.values():
        distribution[result] = distribution.get(result, 0) + 1
    
    total_nodes = len(anonymity_results)
    num_unique = len(get_unique_nodes(anonymity_results, k))
    num_anonymous = total_nodes - num_unique
    
    return {
        'distribution': distribution,
        'total_nodes': total_nodes,
        'unique_nodes': num_unique,
        'anonymous_nodes': num_anonymous,
        'k_anonymous_fraction': num_anonymous / total_nodes if total_nodes > 0 else 0
    }
