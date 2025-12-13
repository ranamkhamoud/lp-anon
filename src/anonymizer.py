import networkx as nx
import numpy as np

from .anonymity_measures import dk_anonymity, vrq_measure, get_unique_nodes
from .link_prediction import AdamicAdarScore


class Anonymizer:
    
    def __init__(self, G, measure='dk', d=1, k=2, scorer=None):
        # store a copy of the graph so we don't modify the original
        self.G = G.copy()
        self.original_G = G.copy()
        self.measure = measure
        self.d = d
        self.k = k
        
        # use adamic-adar scoring if no scorer provided
        if scorer is None:
            self.scorer = AdamicAdarScore()
        else:
            self.scorer = scorer
        
        # track which edges we add and remove
        self.edges_added = []
        self.edges_removed = []
        
        # compute initial anonymity levels
        self.anonymity_results = self.compute_anonymity()
        self.unique_nodes = get_unique_nodes(self.anonymity_results, self.k)
    
    def compute_anonymity(self):
        # computes anonymity level for each node using the chosen measure
        
        if self.measure == 'dk':
            return dk_anonymity(self.G, self.d, self.k)
        elif self.measure == 'vrq':
            vrq_result = vrq_measure(self.G, self.d)
            # extract just the class size from vrq results
            result = {}
            for node, value in vrq_result.items():
                level = value[1]
                result[node] = level
            return result
        else:
            raise ValueError(f"Unknown measure: {self.measure}")
    
    def get_statistics(self):
        # returns summary about current anonymity state
        
        num_unique = len(self.unique_nodes)
        num_anonymous = len(self.G.nodes()) - num_unique
        
        # count how many nodes at each anonymity level
        distribution = {}
        for level in self.anonymity_results.values():
            distribution[level] = distribution.get(level, 0) + 1
        
        return {
            'total_nodes': len(self.G.nodes()),
            'unique_nodes': num_unique,
            'anonymous_nodes': num_anonymous,
            'distribution': distribution,
            'edges_added': len(self.edges_added),
            'edges_removed': len(self.edges_removed),
            'mean_anonymity': np.mean(list(self.anonymity_results.values())),
            'min_anonymity': min(self.anonymity_results.values()),
            'max_anonymity': max(self.anonymity_results.values())
        }
    
    def update_state(self, G=None):
        # recomputes anonymity after graph changes
        
        if G is not None:
            self.G = G
        self.anonymity_results = self.compute_anonymity()
        self.unique_nodes = get_unique_nodes(self.anonymity_results, self.k)
    
    def get_graph(self):
        return self.G
    
    def get_added_edges(self):
        return self.edges_added
    
    def get_removed_edges(self):
        return self.edges_removed
