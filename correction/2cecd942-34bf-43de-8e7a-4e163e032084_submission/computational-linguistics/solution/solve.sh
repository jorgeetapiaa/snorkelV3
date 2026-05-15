#!/bin/bash

# Generate random linguistic data
/app/generate_linguistic_data.sh

# Process linguistic data files in deterministic order
files=($(ls /app/lang_*.json 2>/dev/null | sort))

if [ ${#files[@]} -eq 0 ]; then
    echo "No linguistic data files found"
    exit 1
fi

# Initialize arrays
declare -a lang_data
declare -a transfer_coeffs

# Process each file and extract data
processing_order=1
for file in "${files[@]}"; do
    lang_id=$(jq -r '.language_id' "$file")
    writing_system=$(jq -r '.writing_system' "$file")
    complexity_score=$(jq -r '.linguistic_metrics.complexity_score' "$file")
    num_layers=$(jq -r '.transformer_config.num_layers' "$file")
    tc_outgoing=$(jq -r '.transfer_coefficients.outgoing' "$file")
    tc_incoming=$(jq -r '.transfer_coefficients.incoming' "$file")
    
    # Calculate base attention: (complexity_score × num_layers) / 10
    base_attention=$(awk "BEGIN {printf \"%.6f\", ($complexity_score * $num_layers) / 10}")
    
    # Apply attention saturation: if > 1.0, use 1.0 + ln(attention)
    if (( $(awk "BEGIN {print ($base_attention > 1.0)}") )); then
        cross_lingual_boost=$(awk "BEGIN {printf \"%.6f\", 1.0 + log($base_attention)}")
    else
        cross_lingual_boost=$base_attention
    fi
    
    # Calculate FMS: complexity_score × (1 - 0.1) with boundary [0.1, 3.0]
    fms=$(awk "BEGIN {
        val = $complexity_score * 0.9
        if (val < 0.1) val = 0.1
        if (val > 3.0) val = 3.0
        printf \"%.6f\", val
    }")
    
    # Store data
    lang_data+=("$lang_id|$writing_system|$complexity_score|$base_attention|$cross_lingual_boost|$fms|$processing_order|$tc_outgoing|$tc_incoming")
    transfer_coeffs+=("$tc_outgoing")
    
    processing_order=$((processing_order + 1))
done

# Check transfer coefficient symmetry
asymmetric_pairs=0
total_pairs=0
n=${#lang_data[@]}

for ((i=0; i<n; i++)); do
    for ((j=i+1; j<n; j++)); do
        IFS='|' read -r _ _ _ _ _ _ _ tc_i _ <<< "${lang_data[$i]}"
        IFS='|' read -r _ _ _ _ _ _ _ tc_j _ <<< "${lang_data[$j]}"
        
        diff=$(awk "BEGIN {print ($tc_i - $tc_j) < 0 ? ($tc_j - $tc_i) : ($tc_i - $tc_j)}")
        if (( $(awk "BEGIN {print ($diff > 0.15)}") )); then
            asymmetric_pairs=$((asymmetric_pairs + 1))
        fi
        total_pairs=$((total_pairs + 1))
    done
done

# Apply global penalty if >25% pairs asymmetric
global_penalty_applied="false"
if (( total_pairs > 0 )); then
    asymmetric_ratio=$(awk "BEGIN {print $asymmetric_pairs / $total_pairs}")
    if (( $(awk "BEGIN {print ($asymmetric_ratio > 0.25)}") )); then
        global_penalty_applied="true"
        # Apply 0.9 penalty to all FMS values
        for i in "${!lang_data[@]}"; do
            IFS='|' read -r lang_id ws cs ba clb fms po tco tci <<< "${lang_data[$i]}"
            fms=$(awk "BEGIN {printf \"%.6f\", $fms * 0.9}")
            lang_data[$i]="$lang_id|$ws|$cs|$ba|$clb|$fms|$po|$tco|$tci"
        done
    fi
fi

# Check writing system consistency
declare -A ws_groups
for entry in "${lang_data[@]}"; do
    IFS='|' read -r _ ws cs _ _ _ _ _ _ <<< "$entry"
    ws_groups["$ws"]+="$cs "
done

consistency_violations=0
for ws in "${!ws_groups[@]}"; do
    complexities=(${ws_groups[$ws]})
    if [ ${#complexities[@]} -gt 1 ]; then
        sum=0
        for c in "${complexities[@]}"; do
            sum=$(awk "BEGIN {print $sum + $c}")
        done
        mean=$(awk "BEGIN {print $sum / ${#complexities[@]}}")
        
        variance=0
        for c in "${complexities[@]}"; do
            diff=$(awk "BEGIN {print $c - $mean}")
            variance=$(awk "BEGIN {print $variance + ($diff * $diff)}")
        done
        variance=$(awk "BEGIN {print $variance / ${#complexities[@]}}")
        
        if (( $(awk "BEGIN {print ($variance > 0.2)}") )); then
            consistency_violations=$((consistency_violations + 1))
            # Apply 0.85 penalty
            for i in "${!lang_data[@]}"; do
                IFS='|' read -r lang_id ws_check cs ba clb fms po tco tci <<< "${lang_data[$i]}"
                if [ "$ws_check" = "$ws" ]; then
                    fms=$(awk "BEGIN {printf \"%.6f\", $fms * 0.85}")
                    lang_data[$i]="$lang_id|$ws_check|$cs|$ba|$clb|$fms|$po|$tco|$tci"
                fi
            done
        fi
    fi
done

# Count triangular inequality violations (simplified)
triangular_violations=0
if [ $n -ge 3 ]; then
    for ((i=0; i<n-2; i++)); do
        for ((j=i+1; j<n-1; j++)); do
            for ((k=j+1; k<n; k++)); do
                IFS='|' read -r _ _ _ _ att_i _ _ _ _ <<< "${lang_data[$i]}"
                IFS='|' read -r _ _ _ _ att_j _ _ _ _ <<< "${lang_data[$j]}"
                IFS='|' read -r _ _ _ _ att_k _ _ _ _ <<< "${lang_data[$k]}"
                
                # Check |att_i - att_k| <= |att_i - att_j| + |att_j - att_k| + ε
                diff_ik=$(awk "BEGIN {d = $att_i - $att_k; print d < 0 ? -d : d}")
                diff_ij=$(awk "BEGIN {d = $att_i - $att_j; print d < 0 ? -d : d}")
                diff_jk=$(awk "BEGIN {d = $att_j - $att_k; print d < 0 ? -d : d}")
                
                if (( $(awk "BEGIN {print ($diff_ik > $diff_ij + $diff_jk + 0.001)}") )); then
                    triangular_violations=$((triangular_violations + 1))
                fi
            done
        done
    done
fi

# Calculate statistics
complexity_sum=0
attention_sum=0
attention_sum_sq=0

for entry in "${lang_data[@]}"; do
    IFS='|' read -r _ _ cs _ clb _ _ _ _ <<< "$entry"
    complexity_sum=$(awk "BEGIN {print $complexity_sum + $cs}")
    attention_sum=$(awk "BEGIN {print $attention_sum + $clb}")
    attention_sum_sq=$(awk "BEGIN {print $attention_sum_sq + ($clb * $clb)}")
done

mean_complexity=$(awk "BEGIN {printf \"%.4f\", $complexity_sum / $n}")
attention_mean=$(awk "BEGIN {print $attention_sum / $n}")
attention_variance=$(awk "BEGIN {
    var = ($attention_sum_sq / $n) - ($attention_mean * $attention_mean)
    printf \"%.4f\", var < 0 ? 0 : var
}")

# Sort by FMS (desc), then cross_lingual_boost (desc), then processing_order (asc)
IFS=$'\n' sorted_data=($(printf '%s\n' "${lang_data[@]}" | sort -t'|' -k6,6nr -k5,5nr -k7,7n))

# Generate JSON with exact 4-decimal formatting
cat > /app/linguistic_analysis.json << EOF
{
  "summary": {
    "total_languages": $n,
    "asymmetric_pairs": $asymmetric_pairs,
    "consistency_violations": $consistency_violations,
    "triangular_violations": $triangular_violations,
    "global_penalty_applied": $global_penalty_applied,
    "mean_morphological_complexity": $mean_complexity,
    "attention_variance": $attention_variance
  },
  "results": [
EOF

for i in "${!sorted_data[@]}"; do
    IFS='|' read -r lang_id ws cs ba clb fms po tco tci <<< "${sorted_data[$i]}"
    
    # Calculate transfer coefficient sum
    tc_sum=$(awk "BEGIN {printf \"%.4f\", $tco + $tci}")
    
    if [ $i -gt 0 ]; then
        echo "    ," >> /app/linguistic_analysis.json
    fi
    
    cat >> /app/linguistic_analysis.json << EOF
    {
      "rank": $((i + 1)),
      "processing_order": $po,
      "language_id": "$lang_id",
      "writing_system": "$ws",
      "weighted_morphological_complexity": $(printf "%.4f" $cs),
      "typological_penalty": 0.1000,
      "final_morphological_score": $(printf "%.4f" $fms),
      "base_attention": $(printf "%.4f" $ba),
      "cross_lingual_attention_boost": $(printf "%.4f" $clb),
      "transfer_coefficient_sum": $tc_sum
    }
EOF
done

cat >> /app/linguistic_analysis.json << EOF
  ]
}
EOF

# Generate text report
cat > /app/linguistic_report.txt << EOF
ADVANCED COMPUTATIONAL LINGUISTICS ANALYSIS
==========================================

Constraint Validation Summary:
- Total Languages: $n
- Asymmetric Transfer Pairs: $asymmetric_pairs
- Morphological Consistency Violations: $consistency_violations
- Attention Triangular Inequality Violations: $triangular_violations
- Global Penalty Applied: $([ "$global_penalty_applied" = "true" ] && echo "Yes" || echo "No")

Statistical Measures:
- Mean Morphological Complexity: $mean_complexity
- Attention Score Variance: $attention_variance

Language Ranking (by Final Morphological Score):
EOF

for i in "${!sorted_data[@]}"; do
    IFS='|' read -r lang_id ws cs ba clb fms po tco tci <<< "${sorted_data[$i]}"
    tc_sum=$(awk "BEGIN {printf \"%.4f\", $tco + $tci}")
    fms_formatted=$(printf "%.4f" $fms)
    clb_formatted=$(printf "%.4f" $clb)
    echo "$((i + 1)). $lang_id (order: $po, $ws) - FMS: $fms_formatted, Attention: $clb_formatted, Transfer: $tc_sum" >> /app/linguistic_report.txt
done
