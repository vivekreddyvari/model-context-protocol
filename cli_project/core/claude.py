import requests
import os
import json


class Claude:
    def __init__(self, model: str):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.model = model
        self.base_url = "https://openrouter.ai/api/v1"

    def add_user_message(self, messages: list, message):
        user_message = {
            "role": "user",
            "content": message.get("content", message) if isinstance(message, dict) else message,
        }
        messages.append(user_message)

    def add_assistant_message(self, messages: list, message):
        # Handle different message formats
        if hasattr(message, "choices") and message.choices:
            content = message.choices[0].message.content
        elif isinstance(message, dict) and "content" in message:
            content = message["content"]
        else:
            content = str(message)

        assistant_message = {
            "role": "assistant",
            "content": content,
        }
        messages.append(assistant_message)

    def text_from_message(self, message):
        if hasattr(message, "choices") and message.choices:
            return message.choices[0].message.content
        return ""

    def chat(
        self,
        messages,
        system=None,
        temperature=1.0,
        stop_sequences=[],
        tools=None,
        thinking=False,
        thinking_budget=1024,
    ):
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://github.com",
            "X-Title": "MCP Document Server",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }

        # Llama models don't support tools parameter
        if tools and "llama" not in self.model.lower():
            payload["tools"] = tools

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()

            # Create a simple response object that mimics Anthropic's Message format
            data = response.json()
            return SimpleMessage(data)
        except Exception as e:
            print(f"Error calling OpenRouter: {str(e)}")
            raise


class SimpleMessage:
    """Wrapper to make OpenRouter responses compatible with code expecting Anthropic format"""
    def __init__(self, response_data):
        self.choices = [SimpleChoice(response_data)]
        self.content = [SimpleContent(response_data["choices"][0]["message"]["content"])]

        # Map finish_reason
        finish_reason = response_data["choices"][0].get("finish_reason", "stop")
        self.stop_reason = "tool_use" if finish_reason == "tool_calls" else "end_turn"


class SimpleChoice:
    def __init__(self, response_data):
        self.message = SimpleMessageContent(response_data["choices"][0]["message"]["content"])


class SimpleMessageContent:
    def __init__(self, content):
        self.content = content


class SimpleContent:
    def __init__(self, text):
        self.type = "text"
        self.text = text
