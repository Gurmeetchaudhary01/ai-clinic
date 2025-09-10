import requests

url = "http://127.0.0.1:11434/api/chat"

payload = {
    "model": "mistral",   # 🔹 yaha ab mistral likhna hai
    "messages": [
        {"role": "user", "content": "Hello Lyra, kya haal hai?"}
    ]
}

response = requests.post(url, json=payload, stream=True)

for line in response.iter_lines():
    if line:
        print(line.decode("utf-8"))
