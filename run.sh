#!/bin/bash

echo "🚀 Starting SalesQL Automation"

# Build Go executable if needed
if [ ! -f "./salesql_click_tab" ]; then
    echo "🔨 Building Go executable..."
    go build salesql_click_tab.go
fi

# Always start fresh to avoid conflicts
echo "💡 Starting Chrome with remote debugging..."
pkill -f "chrome.*remote-debugging" 2>/dev/null
sleep 2

# Minimal flags - just what's needed for remote debugging
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
    --remote-debugging-port=9222 \
    --user-data-dir=/tmp/chrome_debug_profile &
    
echo "⏳ Waiting 5 seconds for Chrome to start..."
sleep 5

echo "🎯 Starting contact scraper..."
python3 get_contact_info.py