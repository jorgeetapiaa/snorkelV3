#!/bin/bash
set -euo pipefail

cat > /app/organize_photos.sh << 'EOF'
#!/bin/bash
set -eo pipefail

SOURCE_DIR="/app/photos"
LIBRARY_DIR="/app/library"
DUPLICATES_DIR="/app/duplicates"
MANIFEST_FILE="/app/manifest.csv"

echo "original_path,final_path,status" > "$MANIFEST_FILE"

declare -A seen_hashes
declare -A seq_counters

get_hash() {
    sha256sum "$1" | cut -d' ' -f1
}

# Sanitize model: keep alphanumerics, hyphens, underscores; replace everything
# else with '_', collapse repeated '_', trim leading/trailing '_'. Empty -> Unknown.
sanitize_model() {
    local model="$1"
    local clean
    clean=$(echo "$model" | sed 's/[^a-zA-Z0-9_-]/_/g; s/__*/_/g; s/^_*//; s/_*$//')
    if [ -z "$clean" ]; then
        clean="Unknown"
    fi
    echo "$clean"
}

process_file() {
    local file="$1"
    local rel_path="${file#"$SOURCE_DIR"/}"
    if [ "$rel_path" = "$file" ]; then
        rel_path=$(basename "$file")
    fi

    [ -f "$file" ] && [ -r "$file" ] || return 0

    # Identify supported files purely by extension (not by content).
    local ext="${file##*.}"
    case "${ext,,}" in
        jpg|jpeg|png|gif|bmp|tiff|tif|heic|heif|raw|cr2|nef|orf|arw|dng|mp4|mov) ;;
        *) return 0 ;;
    esac

    local file_hash
    file_hash=$(get_hash "$file")

    # Duplicate detection (hash compared before any move).
    if [ -n "${seen_hashes[$file_hash]:-}" ]; then
        mkdir -p "$DUPLICATES_DIR"
        local dup_name dup_path counter=1
        dup_name=$(basename "$file")
        dup_path="$DUPLICATES_DIR/$dup_name"
        while [ -e "$dup_path" ]; do
            dup_path="$DUPLICATES_DIR/${dup_name%.*}_${counter}.${dup_name##*.}"
            counter=$((counter + 1))
        done
        mv "$file" "$dup_path"
        echo "$rel_path,$dup_path,duplicate" >> "$MANIFEST_FILE"
        return 0
    fi
    seen_hashes[$file_hash]=1

    # EXIF extraction; exiftool failure / missing tags -> empty values.
    local datetime model
    datetime=$(exiftool -s3 -DateTimeOriginal -DateTime -CreateDate "$file" 2>/dev/null | head -n1 || true)
    model=$(exiftool -s3 -Model -CameraModelName "$file" 2>/dev/null | head -n1 || true)

    local year month day hour minute second
    local status="moved"
    local use_unknown_dir=false

    if [[ "$datetime" =~ ^([0-9]{4}):([0-9]{2}):([0-9]{2})\ ([0-9]{2}):([0-9]{2}):([0-9]{2}) ]]; then
        # Date from EXIF.
        year="${BASH_REMATCH[1]}"
        month="${BASH_REMATCH[2]}"
        day="${BASH_REMATCH[3]}"
        hour="${BASH_REMATCH[4]}"
        minute="${BASH_REMATCH[5]}"
        second="${BASH_REMATCH[6]}"
    else
        # No EXIF date: fall back to file mtime.
        local mepoch
        if mepoch=$(stat -c %Y "$file" 2>/dev/null) && [ -n "$mepoch" ]; then
            read -r year month day hour minute second < <(date -d "@$mepoch" +"%Y %m %d %H %M %S")
        else
            # mtime unavailable/invalid: route to unknown/ as exif_fallback.
            use_unknown_dir=true
            status="exif_fallback"
        fi
    fi

    local clean_model
    clean_model=$(sanitize_model "$model")

    local target_dir filename
    if [ "$use_unknown_dir" = true ]; then
        target_dir="$LIBRARY_DIR/unknown"
        local base="${year:-0000}${month:-00}${day:-00}_${hour:-00}${minute:-00}${second:-00}_${clean_model}"
        local key="unknown_${base}"
        local n=$(( ${seq_counters[$key]:-0} + 1 ))
        seq_counters[$key]=$n
        filename=$(printf '%s_%03d.%s' "$base" "$n" "$ext")
    else
        target_dir="$LIBRARY_DIR/$year/$month/$day"
        local base="${year}${month}${day}_${hour}${minute}${second}_${clean_model}"
        local key="${base}"
        local n=$(( ${seq_counters[$key]:-0} + 1 ))
        seq_counters[$key]=$n
        filename=$(printf '%s_%03d.%s' "$base" "$n" "$ext")
    fi

    mkdir -p "$target_dir"
    mv "$file" "$target_dir/$filename"
    echo "$rel_path,$target_dir/$filename,$status" >> "$MANIFEST_FILE"
}

if [ -d "$SOURCE_DIR" ]; then
    while IFS= read -r file; do
        [ -n "$file" ] && process_file "$file"
    done < <(find "$SOURCE_DIR" -type f 2>/dev/null | sort || true)
fi
EOF

chmod +x /app/organize_photos.sh
