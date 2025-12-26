package main

import (
	"bytes"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
)

var defaultPayload = `{"amount": 2, "status": "completed", "gateway": "mpesa", "currency": "KES", "event_id": "16f5-4746-9184-81a8e81c386818091", "metadata": {"product": "EastleighMart", "user_id": 123}, "order_id": "order_67890", "timestamp": "2025-11-30T07:21:04.683255992Z", "payment_id": "e32156cd-6688-4c89-8306-9273039de387", "external_id": "pay_321853d7fffb0ad29d8efd41afc8c174", "gateway_ref": "ws_CO_30112025102051362726700286"}`

func main() {
	url := flag.String("url", "", "Webhook URL to POST to (or set WEBHOOK_URL env)")
	payload := flag.String("payload", "", "Payload to send (default sample)")
	count := flag.Int("n", 1, "How many requests to send")
	flag.Parse()

	if *url == "" {
		if env := os.Getenv("WEBHOOK_URL"); env != "" {
			url = &env
		}
	}

	if *url == "" {
		fmt.Fprintln(os.Stderr, "ERROR: no url provided. Use -url or set WEBHOOK_URL env var")
		os.Exit(2)
	}

	body := defaultPayload
	if *payload != "" {
		body = *payload
	}

	client := &http.Client{}
	for i := 0; i < *count; i++ {
		req, err := http.NewRequest("POST", *url, bytes.NewBufferString(body))
		if err != nil {
			fmt.Fprintln(os.Stderr, "create request:", err)
			os.Exit(1)
		}
		req.Header.Set("Content-Type", "application/json")

		resp, err := client.Do(req)
		if err != nil {
			fmt.Fprintln(os.Stderr, "request failed:", err)
			continue
		}
		b, _ := io.ReadAll(resp.Body)
		resp.Body.Close()
		fmt.Printf("[%d] %s -> %d\n%s\n", i+1, *url, resp.StatusCode, string(b))
	}
}
