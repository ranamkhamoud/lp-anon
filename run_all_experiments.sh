# For testing and experiment reasons
# BUDGETS="0.05 0.10 0.15 0.20 0.25 0.30 0.35 0.40 0.45 0.50 0.55 0.60 0.65 0.70 0.75 0.80 0.85 0.90 0.95 1.00"
# BUDGETS="0.00 0.01 0.02 0.03 0.04 0.05 0.06 0.07 0.08 0.09 0.10"
BUDGETS="0.05 0.10 0.15 0.20 0.25 0.30 0.35 0.40 0.45 0.50"
METHODS=("deletion" "addition" "random" "targeted")
MEASURES=("vrq" "dk")
LP_METHOD="aa"  
K=2
D=1
DATASETS_DIR="datasets"
OUTPUT_DIR="results_all"

mkdir -p "$OUTPUT_DIR"

if [ -d "venv" ]; then
    source venv/bin/activate
fi

echo "Configuration:"
echo "  Budgets: $BUDGETS"
echo "  Methods: ${METHODS[@]}"
echo "  Measures: ${MEASURES[@]}"
echo "  LP Method: $LP_METHOD (Adamic-Adar)"
echo "  k: $K, d: $D"
echo "  Datasets Dir: $DATASETS_DIR"
echo "  Output: $OUTPUT_DIR"
echo ""

DATASETS=()
for file in "$DATASETS_DIR"/*; do
    if [ -f "$file" ]; then
        ext="${file##*.}"
        if [[ "$ext" == "txt" || "$ext" == "csv" || "$ext" == "edgelist" || "$ext" == "edges" ]]; then
            DATASETS+=("$file")
        fi
    fi
done

echo "Found ${#DATASETS[@]} dataset(s):"
for dataset in "${DATASETS[@]}"; do
    echo "  - $(basename "$dataset")"
done
echo ""

TOTAL=$((${#DATASETS[@]} * ${#METHODS[@]} * ${#MEASURES[@]}))
echo "Total experiments to run: $TOTAL"
echo ""
echo "=========================================="
echo ""

COMPLETED=0

get_file_params() {
    local file="$1"
    local filename=$(basename "$file")
    local ext="${file##*.}"
    local delimiter=""
    local nodetype="int"
    
    if [[ "$ext" == "csv" ]]; then
        delimiter=","
    else
        delimiter=""  
    fi
    
    if [[ "$filename" == *"email"* || "$filename" == *"enron"* || "$filename" == *"lastfm"* ]]; then
        nodetype="str"
    fi
    
    echo "$delimiter|$nodetype"
}

for dataset in "${DATASETS[@]}"; do
    dataset_basename=$(basename "$dataset")
    dataset_name="${dataset_basename%.*}"
    
    params=$(get_file_params "$dataset")
    delimiter=$(echo "$params" | cut -d'|' -f1)
    nodetype=$(echo "$params" | cut -d'|' -f2)
    
    echo ""
    echo "========================================"
    echo "DATASET: $dataset_name"
    echo "  File: $dataset_basename"
    echo "  Delimiter: ${delimiter:-whitespace}"
    echo "  Node Type: $nodetype"
    echo "========================================"
    echo ""
    
    if [ -n "$delimiter" ]; then
        delimiter_arg="--delimiter $delimiter"
    else
        delimiter_arg=""
    fi
    
    for method in "${METHODS[@]}"; do
        for measure in "${MEASURES[@]}"; do
            COMPLETED=$((COMPLETED + 1))
            
            method_display=$(echo "$method" | sed 's/./\U&/')
            echo "[$COMPLETED/$TOTAL] $method_display - $measure - $LP_METHOD - $dataset_name"
            
            python main.py \
                --method "$method" \
                --measure "$measure" \
                --budget $BUDGETS \
                --lp-method "$LP_METHOD" \
                --dataset "$dataset" \
                $delimiter_arg \
                --nodetype "$nodetype" \
                --k $K \
                --d $D \
                --output-dir "$OUTPUT_DIR"
            
            echo ""
        done
    done
done

echo ""
echo "=========================================="
echo "DONE YAY"
echo "=========================================="
echo ""
echo "Results saved to: $OUTPUT_DIR/"
echo ""
echo "Recent results:"
ls -lth "$OUTPUT_DIR"/*.csv 2>/dev/null | head -20
echo ""
echo "Total CSV files: $(ls "$OUTPUT_DIR"/*.csv 2>/dev/null | wc -l)"
echo ""

echo "=========================================="
echo "NOW PLOTS"
echo "=========================================="
echo ""

if [ -f "plot_results.py" ]; then
    python plot_results.py "$OUTPUT_DIR"
    echo "Plots done"
fi

echo ""
echo "=========================================="
echo "DONE AAAAAA!"
echo "=========================================="
