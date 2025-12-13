import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import sys
from collections import defaultdict

plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['axes.spines.top'] = False
plt.rcParams['axes.spines.right'] = False
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = 'white'
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 1.2
plt.rcParams['grid.alpha'] = 0.4


def load_all_results(results_dir):
    results_dir = Path(results_dir)
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    csv_files = list(results_dir.glob("*.csv"))
    print(f"found {len(csv_files)} result files")
    
    for csv_file in csv_files:
        filename = csv_file.stem
        parts = filename.split('_')
        
        if len(parts) < 3:
            continue
        
        method = parts[0]   # deletion, addition, random, targeted
        measure = parts[1]  # vrq or dk

        dataset_start_idx = None
        for i, part in enumerate(parts):
            if part.startswith('d') and i > 0 and parts[i-1].startswith('k'):
                dataset_start_idx = i + 1
                break
        
        if dataset_start_idx is None:
            continue
        
        dataset_parts = parts[dataset_start_idx:-1]
        dataset_name = '_'.join(dataset_parts)
        dataset_name = dataset_name.replace('_edges', '').replace('_graph', '')
        
        try:
            df = pd.read_csv(csv_file)
            df['method_name'] = method
            data[dataset_name][method][measure] = df
        except Exception as e:
            print(f"error loading {csv_file.name}: {e}")
            continue
    
    return data


def calculate_metrics(df):
    df = df.copy()
    df['total_nodes'] = (2 * df['num_edges']) / df['avg_degree']
    df['unique_node_fraction'] = df['final_unique'] / df['total_nodes']
    return df


METHODS = ['deletion', 'addition', 'random', 'targeted']
METHOD_LABELS = {
    'deletion': 'LP Deletion',
    'addition': 'LP Addition', 
    'random': 'Random',
    'targeted': 'Targeted'
}
COLORS = {
    'deletion': '#E63946',    
    'addition': '#457B9D',    
    'random': '#2A9D8F',      
    'targeted': '#9B5DE5'     
}
MEASURE_LINESTYLES = {
    'vrq': '-',   
    'dk': '--'    
}


def plot_dataset_results(dataset_name, dataset_data, output_dir):
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))
    
    for method in METHODS:
        for measure in ['vrq', 'dk']:
            if method not in dataset_data or measure not in dataset_data[method]:
                continue
            
            df = calculate_metrics(dataset_data[method][measure])
            df = df.sort_values('budget_fraction')
            
            if len(df) > 0:
                ax.plot(df['budget_fraction'] * 100, 
                       df['unique_node_fraction'] * 100,
                       linewidth=2.5,
                       linestyle=MEASURE_LINESTYLES[measure],
                       color=COLORS[method],
                       alpha=0.9)
    
    ax.set_xlabel('Budget (%)', fontsize=12, fontweight='semibold', color='#333')
    ax.set_ylabel('Unique Nodes (%)', fontsize=12, fontweight='semibold', color='#333')
    ax.set_xlim(0, 105)
    ax.set_ylim(0, 105)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis='both', labelsize=10, colors='#333')
    
    yticks = ax.get_yticks()
    yticklabels = ['' if t == 0 else f'{int(t)}' for t in yticks]
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels)
    
    # create organized legend with two sections
    method_handles, method_labels = [], []
    for method in METHODS:
        if method in dataset_data:
            method_handles.append(plt.Line2D([0], [0], color=COLORS[method], linewidth=3))
            method_labels.append(METHOD_LABELS[method])
    
    style_handles = [
        plt.Line2D([0], [0], color='#555', linewidth=2.5, linestyle='-'),
        plt.Line2D([0], [0], color='#555', linewidth=2.5, linestyle='--')
    ]
    style_labels = ['VRQ', 'd,k-Anonymity']
    
    plt.tight_layout()
    
    # methods legend (top row)
    leg1 = fig.legend(method_handles, method_labels, loc='upper center', ncol=4, fontsize=11,
                      frameon=False, bbox_to_anchor=(0.5, 0.02))
    
    # style legend (bottom row)
    leg2 = fig.legend(style_handles, style_labels, loc='upper center', ncol=2, fontsize=11,
                      frameon=False, bbox_to_anchor=(0.5, -0.04))
    
    fig.add_artist(leg1)
    plt.subplots_adjust(bottom=0.18)
    
    output_path = output_dir / f'{dataset_name}_anonymity_results.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"  saved: {output_path.name}")
    plt.close()


def plot_utility_results(dataset_name, dataset_data, output_dir):
    baseline_clustering = None
    baseline_lcc = None
    for method in METHODS:
        if method in dataset_data and 'vrq' in dataset_data[method]:
            df = dataset_data[method]['vrq']
            if len(df) > 0:
                if 'original_clustering' in df.columns and df.iloc[0]['original_clustering'] > 0:
                    baseline_clustering = df.iloc[0]['original_clustering']
                    baseline_lcc = df.iloc[0]['original_lcc']
                    break
                else:
                    df_sorted = df.sort_values('budget_fraction')
                    baseline_clustering = df_sorted.iloc[0]['clustering_coeff']
                    baseline_lcc = df_sorted.iloc[0]['lcc_fraction']
                    break
    
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    ax = axes[0]
    ax.axhline(y=100, color='#27ae60', linestyle='-', alpha=0.7, linewidth=1.5)
    ax.axvline(x=0, color='#888', linestyle='--', alpha=0.5, linewidth=1)
    
    for method in METHODS:
        for measure in ['vrq', 'dk']:
            if method not in dataset_data or measure not in dataset_data[method]:
                continue
            df = calculate_metrics(dataset_data[method][measure])
            df = df.sort_values('budget_fraction')
            if len(df) > 0 and baseline_clustering:
                # anonymity change = reduction in unique nodes (positive = better, negative = worse)
                initial_unique = df.iloc[0]['initial_unique']
                if initial_unique > 0:
                    anonymity_change = (initial_unique - df['final_unique'].values) / initial_unique * 100
                else:
                    anonymity_change = df['budget_fraction'].values * 0
                utility_retained = (df['clustering_coeff'] / baseline_clustering) * 100
                ax.plot(anonymity_change, utility_retained,
                       linewidth=2, linestyle=MEASURE_LINESTYLES[measure],
                       color=COLORS[method], alpha=0.9)
    
    ax.scatter([0], [100], marker='*', s=150, color='#1a1a1a', zorder=5)
    ax.set_xlabel('Anonymity Change (%)', fontsize=12, fontweight='semibold', color='#333')
    ax.set_ylabel('Clustering Retention (%)', fontsize=12, fontweight='semibold', color='#333')
    ax.tick_params(axis='both', labelsize=10, colors='#333')
    ax.set_ylim(bottom=0)
    
    ax = axes[1]
    ax.axhline(y=100, color='#27ae60', linestyle='-', alpha=0.7, linewidth=1.5)
    ax.axvline(x=0, color='#888', linestyle='--', alpha=0.5, linewidth=1)
    
    for method in METHODS:
        for measure in ['vrq', 'dk']:
            if method not in dataset_data or measure not in dataset_data[method]:
                continue
            df = calculate_metrics(dataset_data[method][measure])
            df = df.sort_values('budget_fraction')
            if len(df) > 0 and baseline_lcc:
                # anonymity change = reduction in unique nodes (positive = better, negative = worse)
                initial_unique = df.iloc[0]['initial_unique']
                if initial_unique > 0:
                    anonymity_change = (initial_unique - df['final_unique'].values) / initial_unique * 100
                else:
                    anonymity_change = df['budget_fraction'].values * 0
                utility_retained = (df['lcc_fraction'] / baseline_lcc) * 100
                ax.plot(anonymity_change, utility_retained,
                       linewidth=2, linestyle=MEASURE_LINESTYLES[measure],
                       color=COLORS[method], alpha=0.9)
    
    ax.scatter([0], [100], marker='*', s=150, color='#1a1a1a', zorder=5)
    ax.set_xlabel('Anonymity Change (%)', fontsize=12, fontweight='semibold', color='#333')
    ax.set_ylabel('LCC Fraction Retained (%)', fontsize=12, fontweight='semibold', color='#333')
    ax.tick_params(axis='both', labelsize=10, colors='#333')
    ax.set_ylim(bottom=0)
    
    # create organized legend with two sections
    method_handles, method_labels = [], []
    for method in METHODS:
        if method in dataset_data:
            method_handles.append(plt.Line2D([0], [0], color=COLORS[method], linewidth=3))
            method_labels.append(METHOD_LABELS[method])
    
    style_handles = [
        plt.Line2D([0], [0], color='#555', linewidth=2.5, linestyle='-'),
        plt.Line2D([0], [0], color='#555', linewidth=2.5, linestyle='--'),
        plt.Line2D([0], [0], marker='*', color='w', markerfacecolor='#1a1a1a', markersize=14, linestyle='None')
    ]
    style_labels = ['VRQ', 'd,k-Anonymity', 'Original']
    
    plt.tight_layout()
    
    # methods legend (top row)
    leg1 = fig.legend(method_handles, method_labels, loc='upper center', ncol=4, fontsize=11,
                      frameon=False, bbox_to_anchor=(0.5, 0.02))
    
    # style legend (bottom row)  
    leg2 = fig.legend(style_handles, style_labels, loc='upper center', ncol=3, fontsize=11,
                      frameon=False, bbox_to_anchor=(0.5, -0.04))
    
    fig.add_artist(leg1)
    plt.subplots_adjust(bottom=0.18)
    
    output_path = output_dir / f'{dataset_name}_utility_results.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"  saved: {output_path.name}")
    plt.close()


def main():
    if len(sys.argv) > 1:
        results_dir = Path(sys.argv[1])
    else:
        results_dir = Path("results_all")
    
    if not results_dir.exists():
        print(f"error: results directory not found: {results_dir}")
        print("usage: python plot_results.py [results_directory]")
        return
    
    all_data = load_all_results(results_dir)
    
    if not all_data:
        print("error: no data found")
        return
    
    for dataset_name in all_data.keys():
        print(f"  - {dataset_name}")
    
    for dataset_name, dataset_data in all_data.items():
        plot_dataset_results(dataset_name, dataset_data, results_dir)
        plot_utility_results(dataset_name, dataset_data, results_dir)


if __name__ == "__main__":
    main()
