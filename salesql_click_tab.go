package main

import (
	"fmt"
	"time"

	"github.com/go-vgo/robotgo"
)

func main() {
    fmt.Println("Starting SalesQL automation...")
    
    // Wait a moment for the browser to be ready
    time.Sleep(2 * time.Second)
    
    // 1. Click SalesQL tab
    fmt.Println("Clicking SalesQL tab at (1410, 220)")
    robotgo.MoveMouse(1410, 220)
    time.Sleep(500 * time.Millisecond)
    robotgo.Click("left", false)
    
    // Wait for SalesQL panel to load
    time.Sleep(3 * time.Second)
    
    // 2. Check if refresh is needed by looking for reveal button
    // If reveal button is not immediately available, try refresh
    fmt.Println("Checking if refresh is needed...")
    
    // Try to click reveal button first
    fmt.Println("Attempting to click Reveal button at (1250, 375)")
    robotgo.MoveMouse(1250, 375)
    time.Sleep(500 * time.Millisecond)
    robotgo.Click("left", false)
    
    // Wait to see if reveal worked
    time.Sleep(2 * time.Second)
    
    // If reveal didn't work (data not loaded), try refresh flow
    fmt.Println("If reveal didn't work, trying refresh flow...")
    
    // 3. Click Refresh button
    fmt.Println("Clicking Refresh button at (1230, 580)")
    robotgo.MoveMouse(1230, 580)
    time.Sleep(500 * time.Millisecond)
    robotgo.Click("left", false)
    
    // Wait for refresh to complete
    time.Sleep(3 * time.Second)
    
    // 4. Click SalesQL tab again (after refresh)
    fmt.Println("Clicking SalesQL tab again at (1410, 220)")
    robotgo.MoveMouse(1410, 220)
    time.Sleep(500 * time.Millisecond)
    robotgo.Click("left", false)
    
    // Wait for SalesQL panel to load again
    time.Sleep(3 * time.Second)
    
    // 5. Click Reveal button again
    fmt.Println("Clicking Reveal button at (1250, 375)")
    robotgo.MoveMouse(1250, 375)
    time.Sleep(500 * time.Millisecond)
    robotgo.Click("left", false)
    
    // Wait for data to load
    time.Sleep(2 * time.Second)
    
    // CRITICAL: Click on main webpage content area to ensure Ctrl+A works properly
    fmt.Println("Clicking main webpage content area at (43, 592) for proper selection")
    robotgo.MoveMouse(43, 592)
    time.Sleep(500 * time.Millisecond)
    robotgo.Click("left", false)
    
    // Brief pause to ensure click is registered
    time.Sleep(1 * time.Second)
    
    fmt.Println("SalesQL automation completed!")
}