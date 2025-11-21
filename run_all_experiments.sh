#!/bin/bash
BUDGETS="0.05 0.10 0.20"

METHODS=("deletion" "addition" "random")

MEASURES=("vrq" "dk")

LP_METHODS=("pa" "aa" "jc")

echo "Configuration:"
echo "  Budgets: $BUDGETS"
echo "  Methods: ${METHODS[@]}"
echo "  Measures: ${MEASURES[@]}"
echo "  LP Methods: ${LP_METHODS[@]}"
echo ""
echo "=========================================="
echo ""

TOTAL=0
COMPLETED=0

for method in "${METHODS[@]}"; do
    for measure in "${MEASURES[@]}"; do
        if [ "$method" = "deletion" ] || [ "$method" = "addition" ]; then
            TOTAL=$((TOTAL + ${#LP_METHODS[@]}))
        else
            TOTAL=$((TOTAL + 1))
        fi
    done
done

echo "Total experiments to run: $TOTAL"
echo ""

for measure in "${MEASURES[@]}"; do
    for lp_method in "${LP_METHODS[@]}"; do
        COMPLETED=$((COMPLETED + 1))
        echo "[$COMPLETED/$TOTAL] Running deletion with $measure measure and $lp_method..."
        python3 main.py --method deletion --measure $measure --budget $BUDGETS --lp-method $lp_method
        echo ""
    done
done

for measure in "${MEASURES[@]}"; do
    for lp_method in "${LP_METHODS[@]}"; do
        COMPLETED=$((COMPLETED + 1))
        echo "[$COMPLETED/$TOTAL] Running addition with $measure measure and $lp_method..."
        python3 main.py --method addition --measure $measure --budget $BUDGETS --lp-method $lp_method
        echo ""
    done
done

# Run random experiments
for measure in "${MEASURES[@]}"; do
    COMPLETED=$((COMPLETED + 1))
    echo "[$COMPLETED/$TOTAL] Running random with $measure measure..."
    python3 main.py --method random --measure $measure --budget $BUDGETS
    echo ""
done

echo "Results files generated:"
ls -lt results_*.csv | head -n $TOTAL

