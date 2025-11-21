import networkx as nx


class PreferentialAttachmentScore:
    def score(self, G, u, v):
        result = nx.preferential_attachment(G, [(u, v)])
        unode, vnode, score = next(result)
        return score


class AdamicAdarScore:
    def score(self, G, u, v):
        result = nx.adamic_adar_index(G, [(u, v)])
        unode, vnode, score = next(result)
        return score


class JaccardCoefficientScore:
    def score(self, G, u, v):
        result = nx.jaccard_coefficient(G, [(u, v)])
        unode, vnode, score = next(result)
        return score


class ResourceAllocationScore:
    def score(self, G, u, v):
        result = nx.resource_allocation_index(G, [(u, v)])
        unode, vnode, score = next(result)
        return score


class CommonNeighborScore:
    def score(self, G, u, v):
        common_neighbors = len(list(nx.common_neighbors(G, u, v)))
        return common_neighbors
