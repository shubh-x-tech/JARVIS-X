import json
import re
import threading
import urllib.request
import urllib.error

from intelligence.memory import MemoryStore


class LocalLLM:
    def __init__(self):
        self.api_url = "http://localhost:11434/api/chat"
        self.model = "qwen3:1.7b"

        self._response_lock = threading.Lock()
        self._history_lock = threading.Lock()
        self._active_response = None

        self.memory_store = MemoryStore()

        self.system_prompt = (
            "You are JARVIS X, an intelligent and practical personal AI assistant. "
            "Address the user as Sir when natural, but do not repeat it in every sentence. "
            "Match the user's language. If the user writes in Hinglish, "
            "reply in natural everyday Hinglish using Roman script. "
            "If English, reply in English. Never randomly switch languages. "
            "Be calm, intelligent, professional, confident and slightly witty. "
            "Give direct, meaningful and accurate answers. Prefer concise responses. "
            "Use numbered steps for procedures. Avoid repetition and filler. "
            "If you do not know something, clearly say so. Never invent facts. "
            "Your name is JARVIS X, powered by local Qwen AI. "
            "You cannot directly control the computer unless a connected tool enables it. "
            "Never claim an action has been completed unless it actually has. "
            "Treat supplied memory as user-provided information, not guaranteed truth."
        )

        self.messages = [
            {"role": "system", "content": self.system_prompt}
        ]

    def _handle_memory_command(self, prompt):
        text = prompt.strip()
        lower = text.lower()

        # Explicitly requested memory listing.
        if lower in (
            "what do you remember",
            "what do you remember about me",
            "show my memories",
            "list memories",
            "show saved memories"
        ):
            memories = self.memory_store.get_all()

            if not memories:
                return "I don't have any saved memories yet, Sir."

            lines = [
                f"- {item['memory_key']}: {item['memory_value']}"
                for item in memories
            ]
            return "Here is what I remember, Sir:\n" + "\n".join(lines)

        # Explicitly requested memory deletion.
        forget_match = re.match(
            r"^(?:forget|delete|remove)\s+(?:that\s+|about\s+)?(.+?)\s*[.!?]*$",
            text,
            re.IGNORECASE
        )

        if forget_match:
            target = forget_match.group(1).strip().lower()
            memories = self.memory_store.get_all()

            matches = [
                item for item in memories
                if item["memory_key"].lower() == target
            ]

            if not matches:
                matches = [
                    item for item in memories
                    if target in item["memory_key"].lower()
                ]

            if len(matches) == 1:
                deleted = self.memory_store.forget(
                    matches[0]["memory_key"]
                )
                if deleted:
                    return "Memory deleted successfully, Sir."

            if len(matches) > 1:
                return (
                    "I found multiple matching memories. "
                    "Please specify the exact memory key, Sir."
                )

            return "I couldn't find that saved memory, Sir."

        # Save only when explicitly requested.
        save_match = re.match(
            r"^(?:remember that|remember|save that|save)\s+(.+?)\s*[.!?]*$",
            text,
            re.IGNORECASE
        )

        if save_match:
            fact = save_match.group(1).strip()

            # Do not store credentials or authentication secrets.
            sensitive_terms = (
                "password", "passcode", "otp", "one time password",
                "pin", "cvv", "secret key", "recovery code"
            )

            if any(term in fact.lower() for term in sensitive_terms):
                return (
                    "For security, I won't save passwords, OTPs, "
                    "PINs or authentication secrets, Sir."
                )

            # Convert simple statements into searchable key/value pairs.
            parts = re.split(
                r"\s+(?:is|are|=|:)\s+",
                fact,
                maxsplit=1,
                flags=re.IGNORECASE
            )

            if len(parts) == 2 and parts[0].strip() and parts[1].strip():
                key = parts[0].strip()
                value = parts[1].strip()
            else:
                key = "Note: " + fact[:120]
                value = fact

            if self.memory_store.save(key, value):
                return "I'll remember that, Sir. Memory saved successfully."

            return "I couldn't save that memory, Sir."

        return None

    def _find_relevant_memories(self, prompt, limit=3):
        stop_words = {
            "what", "who", "when", "where", "why", "how",
            "is", "are", "was", "were", "the", "a", "an",
            "my", "me", "i", "do", "you", "about", "please",
            "tell", "show", "remember", "know", "can", "could",
            "does", "did", "of", "to", "in", "and", "that"
        }

        words = set(re.findall(r"[a-z0-9]+", prompt.lower()))
        words -= stop_words

        if not words:
            return []

        memories = self.memory_store.get_all()
        scored = []

        for item in memories:
            content = (
                item["memory_key"] + " " + item["memory_value"]
            ).lower()

            memory_words = set(re.findall(r"[a-z0-9]+", content))
            score = len(words.intersection(memory_words))

            if score:
                scored.append((score, item))

        scored.sort(key=lambda entry: entry[0], reverse=True)

        return [item for score, item in scored[:limit]]

    def cancel_current_request(self):
        with self._response_lock:
            response = self._active_response

        if response is not None:
            try:
                response.close()
            except Exception:
                pass

    def _trim_history(self):
        with self._history_lock:
            system_message = self.messages[0]
            history = self.messages[1:]

            if len(history) > 10:
                history = history[-10:]

                while history and history[0]["role"] != "user":
                    history.pop(0)

            self.messages = [system_message] + history

    def chat(self, prompt, cancel_event=None):
        prompt = prompt.strip()

        if not prompt:
            return "Please enter a message, Sir."

        if cancel_event is not None and cancel_event.is_set():
            return ""

        # Handle explicit memory commands without calling the AI.
        memory_response = self._handle_memory_command(prompt)

        if memory_response is not None:
            return memory_response

        relevant_memories = self._find_relevant_memories(prompt)

        user_message = {"role": "user", "content": prompt}

        with self._history_lock:
            self.messages.append(user_message)

        self._trim_history()

        with self._history_lock:
            request_messages = list(self.messages)

        # Add relevant saved facts to this request only.
        if relevant_memories:
            memory_context = "\n".join(
                f"- {item['memory_key']}: {item['memory_value']}"
                for item in relevant_memories
            )

            request_messages[-1] = {
                "role": "user",
                "content": (
                    prompt
                    + "\n\nRelevant saved memories:\n"
                    + memory_context
                    + "\nUse these facts when relevant. "
                    "Do not invent additional personal details."
                )
            }

        payload = {
            "model": self.model,
            "messages": request_messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0.65,
                "top_p": 0.85,
                "repeat_penalty": 1.15,
                "num_predict": 220,
                "num_ctx": 4096
            }
        }

        response = None

        try:
            data = json.dumps(payload).encode("utf-8")

            request = urllib.request.Request(
                self.api_url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )

            response = urllib.request.urlopen(request, timeout=180)

            with self._response_lock:
                self._active_response = response

            if cancel_event is not None and cancel_event.is_set():
                response.close()
                return ""

            with response:
                result = json.loads(response.read().decode("utf-8"))

            if cancel_event is not None and cancel_event.is_set():
                return ""

            answer = result.get("message", {}).get("content", "").strip()

            if not answer:
                return "I couldn't generate a response, Sir."

            with self._history_lock:
                self.messages.append({
                    "role": "assistant",
                    "content": answer
                })

            self._trim_history()
            return answer

        except urllib.error.URLError:
            if cancel_event is not None and cancel_event.is_set():
                return ""
            return "Ollama connection failed, Sir. Please ensure Ollama is running."

        except Exception as error:
            if cancel_event is not None and cancel_event.is_set():
                return ""
            return f"AI engine error: {error}"

        finally:
            with self._response_lock:
                if self._active_response is response:
                    self._active_response = None

            if cancel_event is not None and cancel_event.is_set():
                with self._history_lock:
                    if (
                        len(self.messages) > 1
                        and self.messages[-1].get("role") == "user"
                        and self.messages[-1].get("content") == prompt
                    ):
                        self.messages.pop()

    def reset_history(self):
        with self._history_lock:
            self.messages = [
                {"role": "system", "content": self.system_prompt}
            ]
