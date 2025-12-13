import random
import networkx as nx
from src.link_prediction import AdamicAdarScore
from src.anonymity_measures import (
    compute_equivalence_classes,
    get_vulnerable_nodes,
    node_rep
)


def lp_deletion(G, anonymizer, budget, scorer=None):
    # removes edges with lowest link prediction scores
        
    if scorer is None:
        scorer = AdamicAdarScore()
    
    # score all edges
    edge_scores = []
    for u, v in G.edges():
        score = scorer.score(G, u, v)
        edge_scores.append((score, u, v))

    # sort by score (ascending)
    edge_scores.sort()
    
    # delete edges until we hit the budget
    deleted_edges = []
    for score, u, v in edge_scores:
        if len(deleted_edges) >= budget:
            break
        if G.has_edge(u, v):
            G.remove_edge(u, v)
            deleted_edges.append((u, v))
    
    # update the anonymizer with new graph state
    anonymizer.update_state(G)
    anonymizer.edges_removed.extend(deleted_edges)
    
    return len(deleted_edges)


def lp_addition(G, anonymizer, budget, scorer=None, max_candidates=100000):
    # adds edges with highest link prediction scores
    
    if scorer is None:
        scorer = AdamicAdarScore()
    
    # only consider nodes in the largest connected component
    largest_cc = max(nx.connected_components(G), key=len)
    lcc_nodes = list(largest_cc)
    
    # sample random non-edges and score them
    non_edge_scores = []
    sampled_edges = set()
    max_attempts = max_candidates * 10
    attempts = 0
    
    # randomly sample non-edges
    while len(sampled_edges) < max_candidates and attempts < max_attempts:
        attempts += 1
        u = random.choice(lcc_nodes)
        v = random.choice(lcc_nodes)
        edge = (min(u, v), max(u, v))
        
        # check it's a valid non-edge we haven't seen
        if u != v and not G.has_edge(u, v) and edge not in sampled_edges:
            sampled_edges.add(edge)
            score = scorer.score(G, u, v)
            non_edge_scores.append((score, u, v))
    
    # sort by score (descending)
    non_edge_scores.sort(reverse=True)
    
    # add the top-scoring edges
    edges_to_add = []
    for score, u, v in non_edge_scores[:budget]:
        edges_to_add.append((u, v))
    G.add_edges_from(edges_to_add)
    
    # update the anonymizer with new graph state
    anonymizer.update_state(G)
    anonymizer.edges_added.extend(edges_to_add)
    
    return len(edges_to_add)


def random_perturbation(G, anonymizer, budget):
    # randomly delete edges
    edges_list = list(G.edges())
    random.shuffle(edges_list)
    deleted_edges = edges_list[:budget]
    G.remove_edges_from(deleted_edges)
    
    # randomly add edges
    non_edges_list = list(nx.non_edges(G))
    random.shuffle(non_edges_list)
    added_edges = non_edges_list[:budget]
    G.add_edges_from(added_edges)
    
    # update the anonymizer with new graph state
    anonymizer.update_state(G)
    anonymizer.edges_removed.extend(deleted_edges)
    anonymizer.edges_added.extend(added_edges)

    return {
        'edges_deleted': len(deleted_edges),
        'edges_added': len(added_edges),
        'total_perturbations': len(deleted_edges) + len(added_edges)
    }


def targeted(G, anonymizer, budget, scorer=None, save_path=None, del_ratio=0.5):
    # targeted anonymization that focuses on vulnerable nodes
    # phase 1: delete low-score edges from vulnerable nodes
    
    if scorer is None:
        scorer = AdamicAdarScore()
    
    d = anonymizer.d
    k = anonymizer.k
    
    edges_added = []
    edges_deleted = []
    
    # split budget between deletion and addition (50 - 50)
    del_budget = int(budget * del_ratio)
    add_budget = budget - del_budget
    
    # group nodes by their canonical certificate and find vulnerable ones
    cert_to_nodes = compute_equivalence_classes(G, d)
    vulnerable_nodes = get_vulnerable_nodes(cert_to_nodes, k)
        
    # phase 1: delete low lp-score edges from vulnerable nodes
    del_candidates = []
    for node in vulnerable_nodes:
        for neighbor in G.neighbors(node):
            lp_score = scorer.score(G, node, neighbor)
            del_candidates.append((lp_score, node, neighbor))
    
    # sort by lp score ascending (delete lowest scores first)
    del_candidates.sort()
    
    # delete edges but keep at least degree 1
    for lp_score, u, v in del_candidates:
        if len(edges_deleted) >= del_budget:
            break
        if G.has_edge(u, v) and G.degree(u) > 1 and G.degree(v) > 1:
            G.remove_edge(u, v)
            edges_deleted.append((u, v))
        
    # phase 2: merge vulnerable nodes 
    
    # group vulnerable nodes by their degree and neighborhood size representation
    rep_to_nodes = {}
    for node in vulnerable_nodes:
        rep = node_rep(G, node, d)
        if rep not in rep_to_nodes:
            rep_to_nodes[rep] = []
        rep_to_nodes[rep].append(node)
    
   #sort groups by size and process the largest groups first
    added_count = 0
    for rep, nodes in sorted(rep_to_nodes.items(), key=lambda x: -len(x[1])):
        # need at least 2 nodes to merge
        if len(nodes) < 2:
            continue
        
        # pair up nodes and make their neighborhoods identical
        # remove later: takes nodes in pairs: (0,1), (2,3), (4,5)... each pair will be made equivalent.
        for i in range(0, len(nodes) - 1, 2):
            if added_count >= add_budget:
                break
            
            node_a, node_b = nodes[i], nodes[i + 1]
            neighbors_a = set(G.neighbors(node_a))
            neighbors_b = set(G.neighbors(node_b))
            
            # find neighbors that only one node has
            only_in_a = neighbors_a - neighbors_b - {node_b}
            only_in_b = neighbors_b - neighbors_a - {node_a}
            
            # check if we have enough budget to merge these nodes
            changes_needed = len(only_in_a) + len(only_in_b)
            if changes_needed > add_budget - added_count:
                continue
            
            # give node_a all of node_b's unique neighbors
            for neighbor in only_in_b:
                if added_count >= add_budget:
                    break
                if not G.has_edge(node_a, neighbor):
                    G.add_edge(node_a, neighbor)
                    edges_added.append((node_a, neighbor))
                    added_count += 1
            
            # give node_b all of node_a's unique neighbors
            for neighbor in only_in_a:
                if added_count >= add_budget:
                    break
                if not G.has_edge(node_b, neighbor):
                    G.add_edge(node_b, neighbor)
                    edges_added.append((node_b, neighbor))
                    added_count += 1
    
    # update the anonymizer with new graph state
    anonymizer.update_state(G)
    anonymizer.edges_removed.extend(edges_deleted)
    anonymizer.edges_added.extend(edges_added)

    return {
        'edges_deleted': len(edges_deleted),
        'edges_added': len(edges_added),
        'total_perturbations': len(edges_deleted) + len(edges_added)
    }
