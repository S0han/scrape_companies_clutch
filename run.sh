#!/bin/bash

echo "🚀 Starting SalesQL Automation"

# Build Go executable if needed
if [ ! -f "./salesql_click_tab" ]; then
    echo "🔨 Building Go executable..."
    go build salesql_click_tab.go
fi

# Check if Chrome is running with remote debugging
if ! lsof -i :9222 | grep -q Chrome; then
    echo "💡 Starting Chrome with remote debugging..."
    /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome_debug_profile &
    echo "⏳ Waiting 3 seconds for Chrome to start..."
    sleep 3
fi

echo "🎯 Starting contact scraper..."
python3 get_contact_info.py