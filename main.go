package main

import (
	"fmt"
	"time"

	"github.com/go-rod/rod"
)

func main() {
	// Connect to Chrome that should be running on port 9222
	// You must start Chrome using:
	// /Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir="/tmp/chrome-test-profile"
	controlURL := "ws://127.0.0.1:9222"

	fmt.Println("Attempting to connect to Chrome on port 9222...")
	browser := rod.New().ControlURL(controlURL).MustConnect()
	defer browser.MustClose()

	fmt.Println("Connected successfully!")

	// 1. Sign Up Page
	signUpURL := "https://www.esri.com/es-es/arcgis/products/arcgis-cityengine/trial/sign-up"
	fmt.Println("Navigating to sign up page...")
	page := browser.MustPage(signUpURL)
	page.MustWaitLoad()

	fmt.Println("Filling out the sign up form...")
	// Wait for the form to appear
	page.MustElement("#first_name").MustInput("John")
	page.MustElement("#last_name").MustInput("Doe")

	// Note: They block standard emails like @gmail.com. We need a dummy business email.
	page.MustElement("#email").MustInput("john.doe@testcompany.com")

	page.MustElement("#company").MustInput("Test Company LLC")

	// Note: These might need to be explicitly selected based on options in the DOM
	if orgType, err := page.Element("#org_type"); err == nil {
		orgType.MustSelect("Commercial")
	}
	if industry, err := page.Element("#industry"); err == nil {
		industry.MustSelect("Architecture")
	}
	if department, err := page.Element("#department"); err == nil {
		department.MustSelect("Engineering")
	}
	if jobTitle, err := page.Element("#job_title"); err == nil {
		jobTitle.MustSelect("Engineer")
	}
	if country, err := page.Element("#country"); err == nil {
		country.MustSelect("United States")
	}

	if phone, err := page.Element("#phone"); err == nil {
		phone.MustInput("5551234567")
	}

	fmt.Println("Form filled out successfully. Note: You might need to manually solve the reCAPTCHA to submit!")

	// Wait to let you observe the result
	time.Sleep(10 * time.Second)

	// Assuming the sign up completed, the next step in Todo.md is to confirm we can create
	// one building in a new city inside arcgis-cityengine. CityEngine is a desktop app,
	// but maybe there's a web dashboard after sign up?
	fmt.Println("Check the browser to submit the form and proceed.")
}
