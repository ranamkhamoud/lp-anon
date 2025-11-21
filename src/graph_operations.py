import random
import numpy as np
from src.link_prediction import PreferentialAttachmentScore


def lp_deletion(G, anonymizer, budget, scorer=None):
    if scorer is None:
        scorer = PreferentialAttachmentScore()
    edge_scores = []
    
    for u, v in G.edges():
        score = scorer.score(G, u, v)
        edge_scores.append((score, u, v))

    edge_scores.sort()
    
    edges_removed = 0
    deleted_edges = []
    
    for score, u, v in edge_scores:
        if edges_removed >= budget:
            break
        if G.has_edge(u, v):
            G.remove_edge(u, v)
            deleted_edges.append((u, v))
            edges_removed += 1
    
    anonymizer.G = G
    anonymizer.anonymity_levels = anonymizer._compute_anonymity()
    anonymizer.unique_nodes = set(
        node for node, level in anonymizer.anonymity_levels.items() 
        if level < anonymizer.k
    )
    
    return edges_removed, deleted_edges


def lp_addition(G, anonymizer, budget, max_candidates=100000, scorer=None):
    if scorer is None:
        scorer = PreferentialAttachmentScore()
    
    initial_unique_count = len(anonymizer.unique_nodes)
    
    nodes = list(G.nodes())
    n = len(nodes)
    non_edge_scores = []
    
    sampled = 0
    max_attempts = max_candidates * 10 
    attempts = 0
    
    while sampled < max_candidates and attempts < max_attempts:
        attempts += 1
        u = random.choice(nodes)
        v = random.choice(nodes)
        
        if u != v and not G.has_edge(u, v):
            score = scorer.score(G, u, v)
            non_edge_scores.append((score, u, v))
            sampled += 1
    
    non_edge_scores.sort(reverse=True)
    
    edges_added = 0
    edges_rejected = 0
    added_edges = []
    
    # Limit candidates to process based on budget (no need to check way more than needed)
    candidates_to_check = min(len(non_edge_scores), budget * 5)
    
    for idx, (score, u, v) in enumerate(non_edge_scores[:candidates_to_check]):
        if edges_added >= budget:
            break
        
        G.add_edge(u, v)
        added_edges.append((u, v))
        edges_added += 1
    
    anonymizer.G = G
    anonymizer.anonymity_levels = anonymizer._compute_anonymity()
    anonymizer.unique_nodes = set(
        node for node, level in anonymizer.anonymity_levels.items() 
        if level < anonymizer.k
    )
    
    return edges_added


def random_sampling_perturbation(G, anonymizer, budget, split=0.5):
    initial_degrees = dict(G.degree())
    
    deletion_budget = int(budget * split)
    insertion_budget = budget - deletion_budget
    
    edges_deleted = 0
    edges_added = 0
    deleted_edges = []
    added_edges = []
    
    edges_list = list(G.edges())
    random.shuffle(edges_list)
    
    for u, v in edges_list:
        if edges_deleted >= deletion_budget:
            break
        
        current_deg_u = G.degree(u)
        current_deg_v = G.degree(v)
        
        degree_change_u = abs(current_deg_u - 1 - initial_degrees[u])
        degree_change_v = abs(current_deg_v - 1 - initial_degrees[v])
        
        if G.has_edge(u, v):
            G.remove_edge(u, v)
            deleted_edges.append((u, v))
            edges_deleted += 1
    
    nodes = list(G.nodes())
    max_attempts = insertion_budget * 100 
    attempts = 0
    
    while edges_added < insertion_budget and attempts < max_attempts:
        attempts += 1
        
        u = random.choice(nodes)
        v = random.choice(nodes)
        
        if u != v and not G.has_edge(u, v):
            G.add_edge(u, v)
            added_edges.append((u, v))
            edges_added += 1
    
    anonymizer.G = G
    anonymizer.anonymity_levels = anonymizer._compute_anonymity()
    anonymizer.unique_nodes = set(
        node for node, level in anonymizer.anonymity_levels.items() 
        if level < anonymizer.k
    )
    
    return {
        'edges_deleted': edges_deleted,
        'edges_added': edges_added,
        'total_perturbations': edges_deleted + edges_added,
        'deleted_edges': deleted_edges,
        'added_edges': added_edges
    }

