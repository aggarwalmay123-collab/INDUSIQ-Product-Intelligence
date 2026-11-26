"""Optional manual smoke test for the local Ollama connection.

Run with: python -m tests.test_ollama
This intentionally does not run during pytest because it requires a local
Ollama service and a downloaded model.
"""
from ai.client import chat_text, get_model


def main():
    response = chat_text([
        {
            "role": "user",
            "content": "Reply exactly: INDUSIQ OLLAMA CONNECTION SUCCESS",
        }
    ])
    print(f"Model: {get_model()}")
    print(response)


if __name__ == "__main__":
    main()
