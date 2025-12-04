import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import sys
import glob
from collections import defaultdict

def load_all_results(results_dir):
    results_dir = Path(results_dir)
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    csv_files = list(results_dir.glob("*.csv"))
    print(f"Found {len(csv_files)} result files")
    
    for csv_file in csv_files:
        filename = csv_file.stem
        
        parts = filename.split('_')
        
        if len(parts) < 3:
            continue
        
        method = parts[0]  
        measure = parts[1]  
        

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
            print(f"Error loading {csv_file.name}: {e}")
            continue
    
    return data

def calculate_metrics(df):
    df = df.copy()
    df['total_nodes'] = (2 * df['num_edges']) / df['avg_degree']
    df['unique_node_fraction'] = df['final_unique'] / df['total_nodes']
    return df

def plot_dataset_results(dataset_name, dataset_data, output_dir):
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes = axes.flatten()
    
    methods = ['deletion', 'addition', 'random', 'targeted']
    titles = ['Deletion', 'Addition', 'Random', 'Deletion + Repair']
    
    colors = {
        'VRQ': '#2E86AB',           
        'd-k-anonymity': '#A23B72'  
    }
    
    markers = {
        'VRQ': 'o',
        'd-k-anonymity': 's'
    }
    
    measure_map = {
        'vrq': 'VRQ',
        'dk': 'd-k-anonymity'
    }
    
    for idx, (method, title) in enumerate(zip(methods, titles)):
        ax = axes[idx]
        
        if method not in dataset_data:
            ax.text(0.5, 0.5, f'No data for {title}', 
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title(title, fontsize=14, fontweight='bold')
            continue
        
        method_data = dataset_data[method]
        
        # Plot each measure
        for measure_key, measure_name in measure_map.items():
            if measure_key in method_data:
                df = method_data[measure_key]
                df = calculate_metrics(df)
                df = df.sort_values('budget_fraction')
                
                if len(df) > 0:
                    ax.plot(df['budget_fraction'], 
                           df['unique_node_fraction'],
                           marker=markers[measure_name],
                           markersize=8,
                           linewidth=2,
                           label=measure_name,
                           color=colors[measure_name],
                           alpha=0.8)
        
        ax.set_xlabel('Budget Fraction', fontsize=11, fontweight='bold')
        ax.set_ylabel('Fraction of Unique Nodes', fontsize=11, fontweight='bold')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=10)
        ax.legend(loc='best', fontsize=10, framealpha=0.9)
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.set_xlim(0, 0.55)
        y_min, y_max = 0, 1
        ax.set_ylim(y_min, y_max)

        if title == "Random":
            fig_random = plt.figure()
            ax_random = fig_random.add_subplot(111)

            # Copy the lines from the original axis
            for line in ax.lines:
                ax_random.plot(
                    line.get_xdata(),
                    line.get_ydata(),
                    label=line.get_label(),
                    color=line.get_color(),
                    marker=line.get_marker(),
                    linewidth=line.get_linewidth(),
                )

            ax_random.set_xlabel(ax.get_xlabel())
            ax_random.set_ylabel(ax.get_ylabel())
            ax_random.set_title("Random Perturbation", fontsize=14, fontweight='bold')
            ax_random.legend()
            ax_random.grid(True, alpha=0.3, linestyle='--')
            ax_random.set_xlim(ax.get_xlim())
            ax_random.set_ylim(ax.get_ylim())

            fig_random.tight_layout()
            fig_random.savefig("random_plot.png", dpi=300)
            plt.close(fig_random)

    
    clean_name = dataset_name.replace('_', ' ').replace('naive anonymized', '').strip()
    clean_name = clean_name.replace('ca-', '').replace('email', '').strip()
    
    plt.suptitle(f'{clean_name.title()}', 
                 fontsize=16, fontweight='bold', y=0.995)
    plt.tight_layout()
    
    output_path = output_dir / f'{dataset_name}_anonymity_results.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved: {output_path.name}")
    
    plt.close()

def main():
    if len(sys.argv) > 1:
        results_dir = Path(sys.argv[1])
    else:
        results_dir = Path("results_all")
    
    if not results_dir.exists():
        print(f"Error: Results directory not found: {results_dir}")
        print("Usage: python plot_results.py [results_directory]")
        return
    
    all_data = load_all_results(results_dir)
    
    if not all_data:
        print("Error")
        return
    
    for dataset_name in all_data.keys():
        print(f"  - {dataset_name}")
    
    for dataset_name, dataset_data in all_data.items():
        
        plot_dataset_results(dataset_name, dataset_data, results_dir)

if __name__ == "__main__":
    main()

