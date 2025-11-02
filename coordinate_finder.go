package main

import (
	"fmt"

	"github.com/go-vgo/robotgo"
	hook "github.com/robotn/gohook"
)

func main() {
    fmt.Println("🎯 Coordinate Capture")
    fmt.Println("Press C to capture mouse position")
    fmt.Println("Press ESC to finish")
    fmt.Println()
    
    var coordinates [][2]int
    
    // Start event hook
    evtChan := hook.Start()
    defer hook.End()
    
    for {
        evt := <-evtChan
        if evt.Kind == hook.KeyDown {
            if evt.Keycode == 46 { // C key
                x, y := robotgo.GetMousePos()
                coordinates = append(coordinates, [2]int{x, y})
                fmt.Printf("(%d, %d)\n", x, y)
            } else if evt.Keycode == 1 { // ESC
                break
            }
        }
    }
    
    fmt.Println("\nCaptured coordinates:")
    for _, coord := range coordinates {
        fmt.Printf("(%d, %d)\n", coord[0], coord[1])
    }
}