package main

import (
"fmt"
"os"

"github.com/go-rod/rod"
"github.com/go-rod/rod/lib/launcher"
)

func main() {
	l := launcher.NewUserMode().RemoteDebuggingPort(9222)
	u, err := l.Launch()
	if err != nil {
	    // perhaps it's already running and we can just conncet
    u = "ws://127.0.0.1:9222"
}

browser := rod.New().ControlURL(u).MustConnect()
defer browser.MustClose()

pages, _ := browser.Pages()
fmt.Printf("Found %d pages open\n", len(pages))
for i, page := range pages {
info, _ := page.Info()
fmt.Printf("[%d] URL: %s, Title: %s\n", i, info.URL, info.Title)
}
}
