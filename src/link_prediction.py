import networkx as nx


class AdamicAdarScore:
    def score(self, G, u, v):
        try:
            result = nx.adamic_adar_index(G, [(u, v)])
            unode, vnode, score = next(result)
            return score
        except (ZeroDivisionError, ValueError):
            return 0.0



