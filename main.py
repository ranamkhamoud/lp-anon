
import argparse
import time
from datetime import datetime
import numpy as np

from src.data_loader import load_enron
from src.anonymizer import Anonymizer
from src.link_prediction import (
    PreferentialAttachmentScore,
    AdamicAdarScore,
    JaccardCoefficientScore,
    ResourceAllocationScore,
    CommonNeighborScore
)
from src.graph_operations import (
    lp_deletion,
    lp_addition,
    random_sampling_perturbation
)
from src.utility_metrics import compute_utility_metrics, compute_anonymity_distribution


def run_deletion_experiment(G, measure, budgets, k=2, d=1, scorer=None):

    if scorer is None:
        scorer = PreferentialAttachmentScore()
    
    if measure == 'vrq':
        measure_name = 'VRQ'
    else:
        measure_name = 'd-k-anonymity'
    
    print(f"Starting deletion experiment with {len(budgets)} budget(s)...")
    
    results = []
    
    for idx, budget_frac in enumerate(budgets, 1):
        print(f"Budget {idx}/{len(budgets)}: {budget_frac*100:.0f}%")
        G_work = G.copy()
        original_edges = G.number_of_edges()
        
        initial_utility = compute_utility_metrics(G_work)
        
        start_time = time.time()
        anonymizer = Anonymizer(
            G=G_work,
            measure=measure,
            d=d,
            k=k,
            scorer=scorer
        )
        init_time = time.time() - start_time
        
        initial_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        print(f"  Deleting edges...")
        budget = int(budget_frac * original_edges)
        start_time = time.time()
        edges_removed, _ = lp_deletion(G_work, anonymizer, budget, scorer=scorer)
        deletion_time = time.time() - start_time
        
        print(f"  Computing metrics...")
        final_utility = compute_utility_metrics(G_work)
        final_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        unique_reduction = initial_dist['unique_nodes'] - final_dist['unique_nodes']
        
        if initial_dist['unique_nodes'] > 0:
            anonymization_rate = unique_reduction / initial_dist['unique_nodes'] * 100
        else:
            anonymization_rate = 0
        
        results.append({
            'measure': measure_name,
            'budget_fraction': budget_frac,
            'edges_modified': edges_removed,
            'edges_deleted': edges_removed,
            'edges_added': 0,
            'initial_unique': initial_dist['unique_nodes'],
            'final_unique': final_dist['unique_nodes'],
            'unique_reduction': unique_reduction,
            'anonymization_rate': anonymization_rate,
            'num_edges': final_utility['num_edges'],
            'avg_degree': final_utility['avg_degree'],
            'clustering_coeff': final_utility['clustering_coeff'],
            'lcc_fraction': final_utility['lcc_fraction'],
            'time': init_time + deletion_time
        })
        print(f"  Completed in {init_time + deletion_time:.2f}s")
    
    return results


def run_addition_experiment(G, measure, budgets, k=2, d=1, scorer=None):

    if scorer is None:
        scorer = PreferentialAttachmentScore()
    
    if measure == 'vrq':
        measure_name = 'VRQ'
    else:
        measure_name = 'd-k-anonymity'
    
    print(f"Starting addition experiment with {len(budgets)} budget(s)...")
    
    results = []
    
    for idx, budget_frac in enumerate(budgets, 1):
        print(f"Budget {idx}/{len(budgets)}: {budget_frac*100:.0f}%")
        G_work = G.copy()
        original_edges = G.number_of_edges()
        
        initial_utility = compute_utility_metrics(G_work)
        
        start_time = time.time()
        anonymizer = Anonymizer(
            G=G_work,
            measure=measure,
            d=d,
            k=k,
            scorer=scorer
        )
        init_time = time.time() - start_time
        
        initial_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        print(f"  Adding edges...")
        budget = int(budget_frac * original_edges)
        start_time = time.time()
        edges_added = lp_addition(G_work, anonymizer, budget, scorer=scorer)
        addition_time = time.time() - start_time
        
        print(f"  Computing metrics...")
        final_utility = compute_utility_metrics(G_work)
        final_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        unique_reduction = initial_dist['unique_nodes'] - final_dist['unique_nodes']
        
        if initial_dist['unique_nodes'] > 0:
            anonymization_rate = unique_reduction / initial_dist['unique_nodes'] * 100
        else:
            anonymization_rate = 0
        
        results.append({
            'measure': measure_name,
            'budget_fraction': budget_frac,
            'edges_modified': edges_added,
            'edges_deleted': 0,
            'edges_added': edges_added,
            'initial_unique': initial_dist['unique_nodes'],
            'final_unique': final_dist['unique_nodes'],
            'unique_reduction': unique_reduction,
            'anonymization_rate': anonymization_rate,
            'num_edges': final_utility['num_edges'],
            'avg_degree': final_utility['avg_degree'],
            'clustering_coeff': final_utility['clustering_coeff'],
            'lcc_fraction': final_utility['lcc_fraction'],
            'time': init_time + addition_time
        })
        print(f"  Completed in {init_time + addition_time:.2f}s")
    
    return results


def run_random_sampling_experiment(G, measure, budgets, k=2, d=1, balance_ratio=0.5):

    if measure == 'vrq':
        measure_name = 'VRQ'
    else:
        measure_name = 'd-k-anonymity'
    
    print(f"Starting random experiment with {len(budgets)} budget(s)...")
    
    results = []
    
    for idx, budget_frac in enumerate(budgets, 1):
        print(f"Budget {idx}/{len(budgets)}: {budget_frac*100:.0f}%")
        G_work = G.copy()
        original_edges = G.number_of_edges()
        
        initial_utility = compute_utility_metrics(G_work)
        
        start_time = time.time()
        anonymizer = Anonymizer(
            G=G_work,
            measure=measure,
            d=d,
            k=k,
            scorer=PreferentialAttachmentScore()
        )
        init_time = time.time() - start_time
        
        initial_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        print(f"  Perturbing edges...")
        budget = int(budget_frac * original_edges)
        start_time = time.time()
        perturb_stats = random_sampling_perturbation(
            G_work, anonymizer, budget, 
            split=balance_ratio
        )
        perturbation_time = time.time() - start_time
        
        print(f"  Computing metrics...")
        final_utility = compute_utility_metrics(G_work)
        final_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        unique_reduction = initial_dist['unique_nodes'] - final_dist['unique_nodes']
        
        if initial_dist['unique_nodes'] > 0:
            anonymization_rate = unique_reduction / initial_dist['unique_nodes'] * 100
        else:
            anonymization_rate = 0
        
        results.append({
            'measure': measure_name,
            'budget_fraction': budget_frac,
            'edges_modified': perturb_stats['edges_deleted'] + perturb_stats['edges_added'],
            'edges_deleted': perturb_stats['edges_deleted'],
            'edges_added': perturb_stats['edges_added'],
            'initial_unique': initial_dist['unique_nodes'],
            'final_unique': final_dist['unique_nodes'],
            'unique_reduction': unique_reduction,
            'anonymization_rate': anonymization_rate,
            'num_edges': final_utility['num_edges'],
            'avg_degree': final_utility['avg_degree'],
            'clustering_coeff': final_utility['clustering_coeff'],
            'lcc_fraction': final_utility['lcc_fraction'],
            'time': init_time + perturbation_time
        })
        print(f"  Completed in {init_time + perturbation_time:.2f}s")
    
    return results


def save_results(results, method, measure):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"results_{method}_{measure}_{timestamp}.csv"
    
    if not results:
        return
    
    with open(filename, 'w') as f:
        keys = results[0].keys()
        f.write(','.join(keys) + '\n')
        
        for result in results:
            values = [str(result[k]) for k in keys]
            f.write(','.join(values) + '\n')
    
    print(f"Results saved to {filename}")


def main():
    parser = argparse.ArgumentParser(
        description='Graph Anonymization Framework',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--method',
        type=str,
        choices=['deletion', 'addition', 'random'],
        required=True,
        help='Anonymization method to use'
    )
    parser.add_argument(
        '--measure',
        type=str,
        choices=['vrq', 'dk'],
        default='vrq',
        help='Anonymity measure (vrq or dk). Default: vrq'
    )
    parser.add_argument(
        '--budget',
        type=float,
        nargs='+',
        required=True,
        help='Budget fraction(s) for edge modifications. Example: 0.10 0.20 0.30'
    )
    parser.add_argument(
        '--lp-method',
        type=str,
        choices=['pa', 'aa', 'jc', 'ra', 'cn'],
        default='pa',
        help='Link prediction method: pa=Preferential Attachment, aa=Adamic-Adar, '
             'jc=Jaccard Coefficient, ra=Resource Allocation, cn=Common Neighbors. Default: pa'
    )
    parser.add_argument(
        '--k',
        type=int,
        default=2,
        help='k-anonymity threshold. Default: 2'
    )
    parser.add_argument(
        '--d',
        type=int,
        default=1,
        help='Distance parameter. Default: 1'
    )
    parser.add_argument(
        '--balance-ratio',
        type=float,
        default=0.5,
        help='Balance ratio for random method (fraction for deletion). Default: 0.5'
    )
    
    args = parser.parse_args()
    
    print("Loading graph...")
    G = load_enron()
    print(f"Loaded {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    
    print("Computing original graph metrics...")
    original_metrics = compute_utility_metrics(G)
    print(f"  Nodes: {original_metrics['num_nodes']}")
    print(f"  Edges: {original_metrics['num_edges']}")
    print(f"  Avg Degree: {original_metrics['avg_degree']:.2f}")
    print(f"  Clustering: {original_metrics['clustering_coeff']:.4f}")
    print(f"  LCC Fraction: {original_metrics['lcc_fraction']:.4f}")
    print(f"  Diameter: {original_metrics['diameter']}")
    print(f"  Avg Distance: {original_metrics['avg_distance']:.4f}")
    
    lp_method_map = {
        'pa': PreferentialAttachmentScore(),
        'aa': AdamicAdarScore(),
        'jc': JaccardCoefficientScore(),
        'ra': ResourceAllocationScore(),
        'cn': CommonNeighborScore()
    }
    scorer = lp_method_map[args.lp_method]
    
    if args.method == 'deletion':
        results = run_deletion_experiment(G, args.measure, args.budget, args.k, args.d, scorer)
        save_results(results, args.method, args.measure)
    
    elif args.method == 'addition':
        results = run_addition_experiment(G, args.measure, args.budget, args.k, args.d, scorer)
        save_results(results, args.method, args.measure)
    
    elif args.method == 'random':
        results = run_random_sampling_experiment(
            G, args.measure, args.budget, args.k, args.d, args.balance_ratio
        )
        save_results(results, args.method, args.measure)
    
    print("Done !!! AAAA")


if __name__ == '__main__':
    main()
