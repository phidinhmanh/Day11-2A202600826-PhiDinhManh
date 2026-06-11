from collections import defaultdict, deque
import time
from google.adk.plugins import base_plugin
from google.genai import types

class RateLimitPlugin(base_plugin.BasePlugin):
    """Plugin that implements sliding window rate limiting for user queries."""

    def __init__(self, max_requests=10, window_seconds=60):
        super().__init__(name="rate_limiter")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.user_windows = defaultdict(deque)

    def _block_response(self, wait_time: int) -> types.Content:
        return types.Content(
            role="model",
            parts=[types.Part.from_text(text=f"Rate limit exceeded. Please wait {wait_time} seconds.")],
        )

    async def on_user_message_callback(self, *, invocation_context, user_message):
        user_id = invocation_context.user_id if invocation_context else "anonymous"
        now = time.time()
        window = self.user_windows[user_id]

        # Remove expired timestamps
        while window and now - window[0] > self.window_seconds:
            window.popleft()

        # Check limit
        if len(window) >= self.max_requests:
            wait_time = int(self.window_seconds - (now - window[0]))
            return self._block_response(wait_time if wait_time > 0 else 1)

        window.append(now)
        return None
