import networkx as nx


class AdamicAdarScore:
    # higher score = more likely the edge should exist
    
    def score(self, G, u, v):
        try:
            result = nx.adamic_adar_index(G, [(u, v)])
            unode, vnode, score = next(result)
            return score
        except (ZeroDivisionError, ValueError):
            # return 0 if nodes have no common neighbors
            return 0.0
