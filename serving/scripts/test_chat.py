#!/usr/bin/env python3
"""
Test client for central vLLM model serving.
Verifies OpenAI-compatible /v1/chat/completions endpoint.
"""
import json
import urllib.request
import urllib.error
import sys

URL = "http://127.0.0.1:8100/v1/chat/completions"
PAYLOAD = {
    "model": "Qwen/Qwen3-8B",
    "messages": [
        {"role": "system", "content": "You are a helpful AI assistant in the local serving infrastructure."},
        {"role": "user", "content": "Hello! Please reply in Korean: Who are you and what is your purpose in 1 sentence?"}
    ],
    "max_tokens": 128,
    "temperature": 0.3
}

def main():
    print(f"Testing central model serving at {URL}...")
    req = urllib.request.Request(
        URL,
        data=json.dumps(PAYLOAD).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            answer = data["choices"][0]["message"]["content"]
            print("Response status: 200 OK")
            print("Assistant reply:")
            print("--------------------------------------------------")
            print(answer)
            print("--------------------------------------------------")
            print("Model serving verification SUCCESSFUL!")
    except urllib.error.HTTPError as e:
        print(f"HTTP error: {e.code} - {e.read().decode('utf-8')}")
        sys.exit(1)
    except Exception as e:
        print(f"Connection error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
