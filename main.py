import argparse
import time
from datetime import datetime
import numpy as np

from src.data_loader import load_graph
from src.anonymizer import Anonymizer
from src.link_prediction import AdamicAdarScore
from src.graph_operations import (
    lp_deletion,
    lp_addition,
    random_perturbation,
    targeted_delete_repair
)
from src.utility_metrics import compute_utility_metrics, compute_anonymity_distribution


def run_deletion_experiment(G, measure, budgets, k=2, d=1, scorer=None):    
    if scorer is None:
        scorer = AdamicAdarScore()
    
    if measure == 'vrq':
        measure_name = 'VRQ'
    else:
        measure_name = 'd-k-anonymity'
    
    print(f"Starting deletion experiment with {len(budgets)} budget(s)...")
    
    results = []
    
    # try each budget level
    for idx, budget_frac in enumerate(budgets, 1):
        print(f"Budget {idx}/{len(budgets)}: {budget_frac*100:.0f}%")
        G_work = G.copy()
        original_edges = G.number_of_edges()
        
        # measure initial state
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
        
        # delete edges
        print(f"  Deleting edges...")
        budget = int(budget_frac * original_edges)
        start_time = time.time()
        edges_removed = lp_deletion(G_work, anonymizer, budget, scorer=scorer)
        deletion_time = time.time() - start_time
        
        # measure final state
        print(f"  Computing metrics...")
        final_utility = compute_utility_metrics(G_work)
        final_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        # calculate how much we improved anonymity
        unique_reduction = initial_dist['unique_nodes'] - final_dist['unique_nodes']
        
        if initial_dist['unique_nodes'] > 0:
            anonymization_rate = unique_reduction / initial_dist['unique_nodes'] * 100
        else:
            anonymization_rate = 0
        
        # store results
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
            'diameter': final_utility['diameter'],
            'avg_distance': final_utility['avg_distance'],
            'time': init_time + deletion_time
        })
        print(f"  Completed in {init_time + deletion_time:.2f}s")
    
    return results


def run_addition_experiment(G, measure, budgets, k=2, d=1, scorer=None):    
    if scorer is None:
        scorer = AdamicAdarScore()
    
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
        
        # add edges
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
            'diameter': final_utility['diameter'],
            'avg_distance': final_utility['avg_distance'],
            'time': init_time + addition_time
        })
        print(f"  Completed in {init_time + addition_time:.2f}s")
    
    return results


def run_random_sampling_experiment(G, measure, budgets, k=2, d=1):
    # baseline: randomly delete and add edges (no link prediction)
    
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
            scorer=AdamicAdarScore()
        )
        init_time = time.time() - start_time
        
        initial_dist = compute_anonymity_distribution(anonymizer.anonymity_levels, k)
        
        # random perturbation (both delete and add)
        print(f"  Perturbing edges...")
        budget = int(budget_frac * original_edges)
        start_time = time.time()
        perturb_stats = random_perturbation(
            G_work, anonymizer, budget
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
            'diameter': final_utility['diameter'],
            'avg_distance': final_utility['avg_distance'],
            'time': init_time + perturbation_time
        })
        print(f"  Completed in {init_time + perturbation_time:.2f}s")
    
    return results


def run_targeted_experiment(G, measure, budgets, k=2, d=1, scorer=None):
    # delete edges then repair vulnerable nodes by adding edges
    
    if scorer is None:
        scorer = AdamicAdarScore()
    
    if measure == 'vrq':
        measure_name = 'VRQ'
    else:
        measure_name = 'd-k-anonymity'
    
    print(f"Starting targeted delete-repair experiment with {len(budgets)} budget(s)...")
    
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
        
        # targeted delete then repair
        print(f"  Applying targeted delete-repair...")
        budget = int(budget_frac * original_edges)
        start_time = time.time()
        targeted_stats = targeted_delete_repair(
            G_work, 
            anonymizer, 
            budget, 
            scorer=scorer
        )
        targeted_time = time.time() - start_time
        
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
            'edges_modified': targeted_stats['total_perturbations'],
            'edges_deleted': targeted_stats['edges_deleted'],
            'edges_added': targeted_stats['edges_added'],
            'initial_unique': initial_dist['unique_nodes'],
            'final_unique': final_dist['unique_nodes'],
            'unique_reduction': unique_reduction,
            'anonymization_rate': anonymization_rate,
            'num_edges': final_utility['num_edges'],
            'avg_degree': final_utility['avg_degree'],
            'clustering_coeff': final_utility['clustering_coeff'],
            'lcc_fraction': final_utility['lcc_fraction'],
            'diameter': final_utility['diameter'],
            'avg_distance': final_utility['avg_distance'],
            'time': init_time + targeted_time
        })
        print(f"  Completed in {init_time + targeted_time:.2f}s")
    
    return results


def save_results(results, method, measure, dataset_name, lp_method, k, d, output_dir='results'):
    # save experiment results to CSV file
    import os
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    # create filename with all parameters
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{method}_{measure}_lp{lp_method}_k{k}_d{d}_{dataset_name}_{timestamp}.csv"
    filepath = os.path.join(output_dir, filename)
    
    if not results:
        print("No results to save")
        return
    
    # write CSV manually (no pandas needed)
    with open(filepath, 'w') as f:
        keys = results[0].keys()
        f.write(','.join(keys) + '\n')
        
        for result in results:
            values = [str(result[k]) for k in keys]
            f.write(','.join(values) + '\n')
    
    print(f"Results saved to {filepath}")


def main():
    # parse command line arguments
    parser = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--dataset',
        type=str,
        default='datasets/email-Enron-undirected.edgelist'
    )
    parser.add_argument(
        '--method',
        type=str,
        choices=['deletion', 'addition', 'random', 'targeted'],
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
        '--delimiter',
        type=str,
        default=None,
        help='Delimiter for edge list file. Default: whitespace. Use "," for CSV files.'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='results',
        help='Directory to save results. Default: results'
    )
    parser.add_argument(
        '--lp-method',
        type=str,
        default='aa',
        choices=['aa', 'pa'],
        help='Link prediction method (aa=Adamic-Adar). Default: aa'
    )
    parser.add_argument(
        '--nodetype',
        type=str,
        default='int',
        choices=['int', 'str'],
        help='Node type in the graph. Default: int'
    )
    args = parser.parse_args()
    
    # convert nodetype string to actual type
    nodetype = int if args.nodetype == 'int' else str
    
    import os
    dataset_basename = os.path.basename(args.dataset)
    dataset_name = os.path.splitext(dataset_basename)[0]
    
    # load the graph
    print(f"Loading graph from {args.dataset}...")
    try:
        G = load_graph(args.dataset, nodetype=nodetype, delimiter=args.delimiter)
        print(f"Loaded {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    except Exception as e:
        print(f"Error loading dataset: {e}")
        return
    
    # print original graph stats
    print("Computing original graph metrics...")
    original_metrics = compute_utility_metrics(G)
    print(f"  Nodes: {original_metrics['num_nodes']}")
    print(f"  Edges: {original_metrics['num_edges']}")
    print(f"  Avg Degree: {original_metrics['avg_degree']:.2f}")
    print(f"  Clustering: {original_metrics['clustering_coeff']:.4f}")
    print(f"  LCC Fraction: {original_metrics['lcc_fraction']:.4f}")
    print(f"  Diameter: {original_metrics['diameter']}")
    print(f"  Avg Distance: {original_metrics['avg_distance']:.4f}")
    
    # set up link prediction scorer
    if args.lp_method == 'aa':
        scorer = AdamicAdarScore()

    # run the selected experiment
    if args.method == 'deletion':
        results = run_deletion_experiment(G, args.measure, args.budget, args.k, args.d, scorer)
        save_results(results, args.method, args.measure, dataset_name, args.lp_method, args.k, args.d, args.output_dir)
    
    elif args.method == 'addition':
        results = run_addition_experiment(G, args.measure, args.budget, args.k, args.d, scorer)
        save_results(results, args.method, args.measure, dataset_name, args.lp_method, args.k, args.d, args.output_dir)
    
    elif args.method == 'random':
        results = run_random_sampling_experiment(
            G, args.measure, args.budget, args.k, args.d 
        )
        save_results(results, args.method, args.measure, dataset_name, args.lp_method, args.k, args.d, args.output_dir)
    
    elif args.method == 'targeted':
        results = run_targeted_experiment(
            G, args.measure, args.budget, args.k, args.d, scorer
        )
        save_results(results, args.method, args.measure, dataset_name, args.lp_method, args.k, args.d, args.output_dir)
    
    print("Done!")


if __name__ == '__main__':
    main()
