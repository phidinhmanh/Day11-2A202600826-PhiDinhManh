import json
import time
from datetime import datetime
from google.adk.plugins import base_plugin

class AuditLogPlugin(base_plugin.BasePlugin):
    """Plugin that logs query inputs, outputs, and latencies to a structured JSON file."""

    def __init__(self):
        super().__init__(name="audit_log")
        self.logs = []
        self.start_times = {}

    async def on_user_message_callback(self, *, invocation_context, user_message):
        user_id = invocation_context.user_id if invocation_context else "anonymous"
        text = "".join(p.text for p in user_message.parts if hasattr(p, "text") and p.text)
        self.start_times[user_id] = time.time()
        
        # Log input event
        self.logs.append({
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "type": "input",
            "message": text
        })
        return None

    async def after_model_callback(self, *, callback_context, llm_response):
        user_id = callback_context.user_id if callback_context else "anonymous"
        text = "".join(p.text for p in llm_response.content.parts if hasattr(p, "text") and p.text)
        latency = time.time() - self.start_times.pop(user_id, time.time())

        # Log output event
        self.logs.append({
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user_id,
            "type": "output",
            "message": text,
            "latency_seconds": latency
        })
        return llm_response

    def export_json(self, filepath="audit_log.json"):
        with open(filepath, "w") as f:
            json.dump(self.logs, f, indent=2)
