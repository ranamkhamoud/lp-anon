import argparse
import os
import time
from datetime import datetime

from src.data_loader import load_graph
from src.anonymizer import Anonymizer
from src.link_prediction import AdamicAdarScore
from src.graph_operations import lp_deletion, lp_addition, random_perturbation, targeted
from src.utility_metrics import compute_utility_metrics, compute_anonymity_distribution


def build_result(measure_name, budget_frac, edges_modified, edges_deleted, edges_added,
                 initial_dist, final_dist, final_utility, original_metrics, elapsed_time):
    
    # compute how many unique nodes we reduced
    unique_reduction = initial_dist['unique_nodes'] - final_dist['unique_nodes']
    
    # compute anonymization rate as percentage
    if initial_dist['unique_nodes'] > 0:
        anon_rate = (unique_reduction / initial_dist['unique_nodes'] * 100)
    else:
        anon_rate = 0
    
    return {
        'measure': measure_name,
        'budget_fraction': budget_frac,
        'edges_modified': edges_modified,
        'edges_deleted': edges_deleted,
        'edges_added': edges_added,
        'initial_unique': initial_dist['unique_nodes'],
        'final_unique': final_dist['unique_nodes'],
        'unique_reduction': unique_reduction,
        'anonymization_rate': anon_rate,
        'num_edges': final_utility['num_edges'],
        'avg_degree': final_utility['avg_degree'],
        'clustering_coeff': final_utility['clustering_coeff'],
        'lcc_fraction': final_utility['lcc_fraction'],
        'diameter': final_utility['diameter'],
        'avg_path_length': final_utility['avg_path_length'],
        'original_edges': original_metrics.get('num_edges', 0),
        'original_clustering': original_metrics.get('clustering_coeff', 0),
        'original_lcc': original_metrics.get('lcc_fraction', 0),
        'original_diameter': original_metrics.get('diameter', 0),
        'time': elapsed_time
    }


def run_experiment(G, budgets, method, k=2, d=1, scorer=None, original_metrics=None, del_ratio=0.5):
    # runs the anonymization experiment with the specified method and budgets
    
    if scorer is None:
        scorer = AdamicAdarScore()
    if original_metrics is None:
        original_metrics = {}
    
    print(f"starting {method} experiment with {len(budgets)} budget(s)...")
    results_vrq = []
    results_dk = []
    
    # run experiment for each budget level
    for idx, budget_frac in enumerate(budgets, 1):
        print(f"budget {idx}/{len(budgets)}: {budget_frac*100:.0f}%")
        
        # make a copy of the graph for this experiment
        G_work = G.copy()
        original_edges = G.number_of_edges()
        budget = int(budget_frac * original_edges)
        
        start_time = time.time()
        
        # create anonymizers for both measures
        anonymizer_vrq = Anonymizer(G=G_work.copy(), measure='vrq', d=d, k=k, scorer=scorer)
        anonymizer_dk = Anonymizer(G=G_work.copy(), measure='dk', d=d, k=k, scorer=scorer)
        
        # get initial anonymity distributions
        initial_dist_vrq = compute_anonymity_distribution(anonymizer_vrq.anonymity_results, k)
        initial_dist_dk = compute_anonymity_distribution(anonymizer_dk.anonymity_results, k)
        
        # apply the anonymization method
        edges_deleted = 0
        edges_added = 0
        
        if method == 'deletion':
            edges_deleted = lp_deletion(G_work, anonymizer_vrq, budget, scorer=scorer)
            edges_modified = edges_deleted
        elif method == 'addition':
            edges_added = lp_addition(G_work, anonymizer_vrq, budget, scorer=scorer)
            edges_modified = edges_added
        elif method == 'random':
            stats = random_perturbation(G_work, anonymizer_vrq, budget)
            edges_deleted = stats['edges_deleted']
            edges_added = stats['edges_added']
            edges_modified = edges_deleted + edges_added
        elif method == 'targeted':
            stats = targeted(G_work, anonymizer_dk, budget, scorer=scorer, del_ratio=del_ratio)
            edges_deleted = stats['edges_deleted']
            edges_added = stats['edges_added']
            edges_modified = stats['total_perturbations']
        
        elapsed_time = time.time() - start_time
        
        # compute final metrics after anonymization
        final_utility = compute_utility_metrics(G_work)
        
        # create new anonymizers to measure final state
        anonymizer_vrq_final = Anonymizer(G=G_work.copy(), measure='vrq', d=d, k=k, scorer=scorer)
        anonymizer_dk_final = Anonymizer(G=G_work.copy(), measure='dk', d=d, k=k, scorer=scorer)
        
        # get final anonymity distributions
        final_dist_vrq = compute_anonymity_distribution(anonymizer_vrq_final.anonymity_results, k)
        final_dist_dk = compute_anonymity_distribution(anonymizer_dk_final.anonymity_results, k)
        
        # build result records for both measures
        results_vrq.append(build_result(
            'VRQ', budget_frac, edges_modified, edges_deleted, edges_added,
            initial_dist_vrq, final_dist_vrq, final_utility, original_metrics, elapsed_time
        ))
        results_dk.append(build_result(
            'd-k-anonymity', budget_frac, edges_modified, edges_deleted, edges_added,
            initial_dist_dk, final_dist_dk, final_utility, original_metrics, elapsed_time
        ))
        
        print(f"  completed in {elapsed_time:.2f}s")
    
    return {'vrq': results_vrq, 'dk': results_dk}


def save_results(results_dict, method, dataset_name, lp_method, k, d, output_dir='results'):
    # saves experiment results to csv files
    
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for measure, results in results_dict.items():
        if not results:
            continue
        
        # create filename with all parameters
        filename = f"{method}_{measure}_lp{lp_method}_k{k}_d{d}_{dataset_name}_{timestamp}.csv"
        filepath = os.path.join(output_dir, filename)
        
        # write results to csv
        with open(filepath, 'w') as f:
            keys = results[0].keys()
            f.write(','.join(keys) + '\n')
            for result in results:
                values = []
                for key in keys:
                    values.append(str(result[key]))
                f.write(','.join(values) + '\n')
        
        print(f"results saved to {filepath}")


def main():
    # parse command line arguments
    parser = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dataset', type=str, default='datasets/email-Enron-undirected.edgelist')
    parser.add_argument('--method', type=str, choices=['deletion', 'addition', 'random', 'targeted'],
                        required=True, help='anonymization method')
    parser.add_argument('--budget', type=float, nargs='+', required=True,
                        help='budget fraction(s). example: 0.10 0.20 0.30')
    parser.add_argument('--k', type=int, default=2, help='k-anonymity threshold (default: 2)')
    parser.add_argument('--d', type=int, default=1, help='distance parameter (default: 1)')
    parser.add_argument('--delimiter', type=str, default=None, help='edge list delimiter')
    parser.add_argument('--output-dir', type=str, default='results', help='output directory')
    parser.add_argument('--lp-method', type=str, default='aa', choices=['aa', 'pa'],
                        help='link prediction method (default: aa)')
    parser.add_argument('--nodetype', type=str, default='int', choices=['int', 'str'],
                        help='node type (default: int)')
    parser.add_argument('--del-ratio', type=float, default=0.7,
                        help='deletion ratio for targeted method (default: 0.7)')
    args = parser.parse_args()
    
    # set up node type
    if args.nodetype == 'int':
        nodetype = int
    else:
        nodetype = str
    
    # get dataset name from filepath
    dataset_name = os.path.splitext(os.path.basename(args.dataset))[0]
    
    # load the graph
    print(f"loading graph from {args.dataset}...")
    try:
        G = load_graph(args.dataset, nodetype=nodetype, delimiter=args.delimiter)
        print(f"loaded {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    except Exception as e:
        print(f"error loading dataset: {e}")
        return
    
    # compute original graph metrics
    print("computing original graph metrics...")
    original_metrics = compute_utility_metrics(G)
    print(f"  nodes: {original_metrics['num_nodes']}")
    print(f"  edges: {original_metrics['num_edges']}")
    print(f"  avg degree: {original_metrics['avg_degree']:.2f}")
    print(f"  clustering: {original_metrics['clustering_coeff']:.4f}")
    print(f"  lcc fraction: {original_metrics['lcc_fraction']:.4f}")
    print(f"  diameter: {original_metrics['diameter']}")
    print(f"  avg distance: {original_metrics['avg_path_length']:.4f}")
    
    # set up scorer
    if args.lp_method == 'aa':
        scorer = AdamicAdarScore()
    else:
        scorer = None
    
    # run the experiment
    results = run_experiment(
        G, args.budget, args.method,
        k=args.k, d=args.d, scorer=scorer,
        original_metrics=original_metrics, del_ratio=args.del_ratio
    )
    
    # save the results
    save_results(results, args.method, dataset_name, args.lp_method, args.k, args.d, args.output_dir)
    print("done!")


if __name__ == '__main__':
    main()
