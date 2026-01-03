#!/bin/bash

# Example usage of the PDF translation script with 529 error handling

# Install dependencies
pip install -r requirements.txt

# Set your Claude API key
export CLAUDE_API_KEY=<CLAUDE_API_KEY>

# Check optimal timing first
python robust_translation_config.py

echo "Starting translation with robust error handling..."

# RECOMMENDED: Start with a small test chunk
# echo "Testing with pages 1-3 first..."
# python pdf_translator.py "Naval_Almanack.pdf" 1 3 \
#     --api-key $CLAUDE_API_KEY \
#     --delay 5.0

# If test successful, proceed with small chunks during optimal times
# echo "Processing in small chunks to handle 529 errors..."

# Chunk 1: Pages 1-15 (small chunk to test waters)
# python pdf_translator.py "Naval_Almanack.pdf" 1 15 \
#     --api-key $CLAUDE_API_KEY \
#     --output-dir "book_translation" \
#     --delay 5.0

# If 529 errors occur, increase delay and reduce chunk size
# echo "If you get 529 errors, use these commands instead:"

# RECOVERY MODE: After 529 errors - very conservative
# python pdf_translator.py "Naval_Almanack.pdf" 1 10 \
#     --api-key $CLAUDE_API_KEY \
#     --output-dir "book_translation" \
#     --delay 15.0

# NIGHT/OFF-PEAK PROCESSING: Faster processing during low traffic
# python pdf_translator.py "Naval_Almanack.pdf" 1 25 \
#     --api-key $CLAUDE_API_KEY \
#     --output-dir "book_translation" \
#     --delay 3.0

# COMPLETE BOOK PROCESSING STRATEGY:
# echo "Recommended approach for 250-page book:"

# Phase 1: Test run
# python pdf_translator.py "Naval_Almanack.pdf" 1 5 --api-key $CLAUDE_API_KEY --delay 5.0

# Phase 2: Small chunks with monitoring
for i in {1..25}; do
    start=$((($i-1)*10 + 1))
    end=$(($i*10))
    if [ $end -gt 250 ]; then
        end=250
    fi
    
    echo "Processing pages $start to $end..."
    python pdf_translator.py "Eric-Jorgenson_The-Almanack-of-Naval-Ravikant_Final.pdf" $start $end \
        --api-key $CLAUDE_API_KEY \
        --output-dir "book_translation" \
        --delay 10.0
    
    # Wait between chunks if needed
    if [ $i -lt 25 ]; then
        echo "Waiting 30 seconds between chunks..."
        sleep 30
    fi
    
    # Break if we've processed all pages
    if [ $end -eq 250 ]; then
        break
    fi
done

# echo "Translation complete! Check the book_translation directory for output files."