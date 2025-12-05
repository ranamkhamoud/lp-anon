import random
import numpy as np
from src.link_prediction import AdamicAdarScore 
from src.anonymity_measures import get_d_neighborhood


def lp_deletion(G, anonymizer, budget, scorer=None):
    # delete edges with LOWEST link prediction scores (least likely to exist)
    if scorer is None:
        scorer = AdamicAdarScore()
    
    # score all edges
    edge_scores = []
    for u, v in G.edges():
        score = scorer.score(G, u, v)
        edge_scores.append((score, u, v))

    # lowest scores first
    edge_scores.sort()
    
    num_deleted = 0
    deleted_edges = []
    
    # delete edges starting from lowest score
    for score, u, v in edge_scores:
        if num_deleted >= budget:
            break
        if G.has_edge(u, v):
            G.remove_edge(u, v)
            deleted_edges.append((u, v))
            num_deleted += 1
    
    # update anonymizer state after modifications
    anonymizer.G = G
    anonymizer.anonymity_levels = anonymizer._compute_anonymity()
    anonymizer.unique_nodes = set(
        node for node, level in anonymizer.anonymity_levels.items() 
        if level < anonymizer.k
    )
    
    anonymizer.edges_removed.extend(deleted_edges)
    
    return num_deleted


def lp_addition(G, anonymizer, budget, max_candidates=100000, scorer=None):
    # add edges with HIGHEST link prediction scores (most likely to exist)
    if scorer is None:
        scorer = AdamicAdarScore()
    
    nodes = list(G.nodes())
    non_edge_scores = []
    
    # sample random non-edges and score them
    sampled = 0
    max_attempts = max_candidates * 10 
    attempts = 0
    
    while sampled < max_candidates and attempts < max_attempts:
        attempts += 1
        u = random.choice(nodes)
        v = random.choice(nodes)
        
        # only consider valid non-edges
        if u != v and not G.has_edge(u, v):
            score = scorer.score(G, u, v)
            non_edge_scores.append((score, u, v))
            sampled += 1
    
    # sort descending, highest scores first
    non_edge_scores.sort(reverse=True)
    
    num_added = 0
    added_edges = []
    
    # check more candidates than budget in case some fail
    candidates_to_check = min(len(non_edge_scores), budget * 5)
    
    # add edges starting from highest score
    for idx, (score, u, v) in enumerate(non_edge_scores[:candidates_to_check]):
        if num_added >= budget:
            break
        
        G.add_edge(u, v)
        added_edges.append((u, v))
        num_added += 1
    
    # update anonymizer state
    anonymizer.G = G
    anonymizer.anonymity_levels = anonymizer._compute_anonymity()
    anonymizer.unique_nodes = set(
        node for node, level in anonymizer.anonymity_levels.items() 
        if level < anonymizer.k
    )
    
    anonymizer.edges_added.extend(added_edges)
    
    return num_added


def random_perturbation(G, anonymizer, budget):
    # randomly delete and add edges
    deletion_budget = budget
    insertion_budget = budget
    
    num_deleted = 0
    num_added = 0
    deleted_edges = []
    added_edges = []
    
    # randomly shuffle edges and delete some
    edges_list = list(G.edges())
    random.shuffle(edges_list)
    
    for u, v in edges_list:
        if num_deleted >= deletion_budget:
            break
        
        if G.has_edge(u, v):
            G.remove_edge(u, v)
            deleted_edges.append((u, v))
            num_deleted += 1
    
    # randomly add edges
    nodes = list(G.nodes())
    max_attempts = insertion_budget * 100 
    attempts = 0
    
    while num_added < insertion_budget and attempts < max_attempts:
        attempts += 1
        
        u = random.choice(nodes)
        v = random.choice(nodes)
        
        if u != v and not G.has_edge(u, v):
            G.add_edge(u, v)
            added_edges.append((u, v))
            num_added += 1
    
    # update anonymizer state
    anonymizer.G = G
    anonymizer.anonymity_levels = anonymizer._compute_anonymity()
    anonymizer.unique_nodes = set(
        node for node, level in anonymizer.anonymity_levels.items() 
        if level < anonymizer.k
    )
    
    anonymizer.edges_removed.extend(deleted_edges)
    anonymizer.edges_added.extend(added_edges)

    return {
        'edges_deleted': num_deleted,
        'edges_added': num_added,
        'total_perturbations': num_deleted + num_added
    }


def targeted_delete_repair(G, anonymizer, budget, scorer=None):
    # first delete low-score edges, then repair by adding edges to vulnerable nodes
    import networkx as nx
    
    if scorer is None:
        scorer = AdamicAdarScore()
    
    # step 1: delete edges using link prediction
    num_deleted = lp_deletion(G, anonymizer, budget, scorer=scorer)

    # step 2: identify nodes that need repair (anonymity < k)
    repair_candidates = []
    for node, anonymity_level in anonymizer.anonymity_levels.items():
        if anonymity_level < anonymizer.k:
            # priority = how far below k they are
            priority = anonymizer.k - anonymity_level
            repair_candidates.append((priority, node))
    
    # sort by priority
    repair_candidates.sort(reverse=True)

    # find candidate edges to add for repair
    repair_edge_candidates = []
    
    for priority, node in repair_candidates:
        # get 1-hop and 2-hop neighbors
        one_hop = set(G.neighbors(node))
        two_hop = set()
        for neighbor in one_hop:
            two_hop.update(G.neighbors(neighbor))
        
        # only consider 2-hop nodes (not already connected)
        two_hop_only = two_hop - one_hop - {node}
        
        # score potential edges to 2-hop neighbors
        node_candidates = []
        for neighbor in two_hop_only:
            if not G.has_edge(node, neighbor):
                lp_score = scorer.score(G, node, neighbor)
                node_candidates.append((lp_score, node, neighbor))
        
        # sort by link prediction score
        node_candidates.sort(reverse=True)
        repair_edge_candidates.extend(node_candidates)
    
    # sort all repair candidates by score
    repair_edge_candidates.sort(reverse=True)

    # add repair edges
    repair_budget = int(budget)
    num_added = 0
    added_edges = []
    
    for score, u, v in repair_edge_candidates:
        if num_added >= repair_budget:
            break
        
        if not G.has_edge(u, v) and u != v:
            G.add_edge(u, v)
            added_edges.append((u, v))
            num_added += 1
    
    # update anonymizer state
    anonymizer.G = G
    anonymizer.anonymity_levels = anonymizer._compute_anonymity()
    anonymizer.unique_nodes = set(
        node for node, level in anonymizer.anonymity_levels.items() 
        if level < anonymizer.k
    )
    
    anonymizer.edges_added.extend(added_edges)
    
    return {
        'edges_deleted': num_deleted,
        'edges_added': num_added,
        'total_perturbations': num_deleted + num_added
    }
