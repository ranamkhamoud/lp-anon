BUDGETS="0 0.05 0.10 0.15 0.20 0.25 0.30 0.35 0.40 0.45 0.50 0.55 0.60 0.65 0.70 0.75 0.80 0.85 0.90 0.95 1.00"
METHODS=("deletion" "addition" "random" "targeted")
LP_METHOD="aa"  
K=2
D=1
DATASETS_DIR="datasets"
OUTPUT_DIR="results"

mkdir -p "$OUTPUT_DIR"

if [ -d "venv" ]; then
    source venv/bin/activate
fi

echo "Configuration:"
echo "  Budgets: $BUDGETS"
echo "  Methods: ${METHODS[@]}"
echo "  Measures: VRQ + DK (computed together)"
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

TOTAL=$((${#DATASETS[@]} * ${#METHODS[@]}))
echo "Total experiments to run: $TOTAL (each computes both VRQ and DK)"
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
    
    nodetype="int"
    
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
        COMPLETED=$((COMPLETED + 1))
        
        method_display="$method"
        echo "[$COMPLETED/$TOTAL] $method_display - VRQ+DK - $LP_METHOD - $dataset_name"
        
        python main.py \
            --method "$method" \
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
