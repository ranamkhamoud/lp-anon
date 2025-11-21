import networkx as nx
import numpy as np

from .anonymity_measures import dk_anonymity, vrq_measure, get_unique_nodes
from .link_prediction import PreferentialAttachmentScore


class Anonymizer:
    def __init__(self, G, measure='dk', d=1, k=2, scorer=None):
        self.G = G.copy()
        self.original_G = G.copy()
        self.measure = measure
        self.d = d
        self.k = k
        
        if scorer is None:
            self.scorer = PreferentialAttachmentScore()
        else:
            self.scorer = scorer
        
        self.edges_added = []
        self.edges_removed = []
        
        self.anonymity_levels = self._compute_anonymity()
        self.unique_nodes = get_unique_nodes(self.G, self.anonymity_levels, self.k)
    
    def _compute_anonymity(self):
        if self.measure == 'dk':
            return dk_anonymity(self.G, self.d, self.k)
        elif self.measure == 'vrq':
            vrq_result = vrq_measure(self.G, self.d)
            return {node: level for node, (sig, level) in vrq_result.items()}
        else:
            raise ValueError(f"Unknown measure: {self.measure}")
    
    def get_statistics(self):
        num_unique = len(self.unique_nodes)
        num_anonymous = len(self.G.nodes()) - num_unique
        
        distribution = {}
        for level in self.anonymity_levels.values():
            distribution[level] = distribution.get(level, 0) + 1
        
        return {
            'total_nodes': len(self.G.nodes()),
            'unique_nodes': num_unique,
            'anonymous_nodes': num_anonymous,
            'distribution': distribution,
            'edges_added': len(self.edges_added),
            'edges_removed': len(self.edges_removed),
            'mean_anonymity': np.mean(list(self.anonymity_levels.values())),
            'min_anonymity': min(self.anonymity_levels.values()),
            'max_anonymity': max(self.anonymity_levels.values())
        }
    
    def get_graph(self):
        return self.G
    
    def get_added_edges(self):
        return self.edges_added
    
    def get_removed_edges(self):
        return self.edges_removed
