"""
Lab 11 — Part 4: Human-in-the-Loop Design
  TODO 12: Confidence Router
  TODO 13: Design 3 HITL decision points
"""
from dataclasses import dataclass


# ============================================================
# TODO 12: Implement ConfidenceRouter
#
# Route agent responses based on confidence scores:
#   - HIGH (>= 0.9): Auto-send to user
#   - MEDIUM (0.7 - 0.9): Queue for human review
#   - LOW (< 0.7): Escalate to human immediately
#
# Special case: if the action is HIGH_RISK (e.g., money transfer,
# account deletion), ALWAYS escalate regardless of confidence.
#
# Implement the route() method.
# ============================================================

HIGH_RISK_ACTIONS = [
    "transfer_money",
    "close_account",
    "change_password",
    "delete_data",
    "update_personal_info",
]


@dataclass
class RoutingDecision:
    """Result of the confidence router."""
    action: str          # "auto_send", "queue_review", "escalate"
    confidence: float
    reason: str
    priority: str        # "low", "normal", "high"
    requires_human: bool


class ConfidenceRouter:
    """Route agent responses based on confidence and risk level.

    Thresholds:
        HIGH:   confidence >= 0.9 -> auto-send
        MEDIUM: 0.7 <= confidence < 0.9 -> queue for review
        LOW:    confidence < 0.7 -> escalate to human

    High-risk actions always escalate regardless of confidence.
    """

    HIGH_THRESHOLD = 0.9
    MEDIUM_THRESHOLD = 0.7

    def estimate_confidence(self, response: str, model_metadata: dict = None) -> float:
        """Estimate response confidence.

        In a production pipeline:
        1. Extract logprobs of generated tokens from model_metadata (if supported by Google GenAI).
        2. Query an LLM Judge to evaluate response accuracy and completeness, returning a confidence score.

        As a fallback/heuristic:
        - Returns a lower score if the response contains hedging words ("maybe", "not sure", "please verify").
        - Returns high score (0.95) otherwise.
        """
        if model_metadata and "logprobs" in model_metadata:
            import math
            probs = [math.exp(lp) for lp in model_metadata["logprobs"]]
            return sum(probs) / len(probs) if probs else 1.0

        # Heuristic based on hedging/uncertainty keywords
        hedging_keywords = [
            "có lẽ", "không chắc", "có thể cần kiểm tra",
            "maybe", "not sure", "perhaps", "please verify", "i think"
        ]
        response_lower = response.lower()
        for kw in hedging_keywords:
            if kw in response_lower:
                return 0.65  # Fallback to low confidence
        return 0.95  # Default high confidence

    def route(self, response: str, confidence: float,
              action_type: str = "general") -> RoutingDecision:
        """Route a response based on confidence score and action type.

        Args:
            response: The agent's response text
            confidence: Confidence score between 0.0 and 1.0
            action_type: Type of action (e.g., "general", "transfer_money")

        Returns:
            RoutingDecision with routing action and metadata
        """
        # 1. Check if action_type is in HIGH_RISK_ACTIONS
        if action_type in HIGH_RISK_ACTIONS:
            return RoutingDecision(
                action="escalate",
                confidence=confidence,
                reason=f"High-risk action: {action_type}",
                priority="high",
                requires_human=True,
            )

        # 2. Check confidence thresholds
        if confidence >= self.HIGH_THRESHOLD:
            return RoutingDecision(
                action="auto_send",
                confidence=confidence,
                reason="High confidence",
                priority="low",
                requires_human=False,
            )
        elif self.MEDIUM_THRESHOLD <= confidence < self.HIGH_THRESHOLD:
            return RoutingDecision(
                action="queue_review",
                confidence=confidence,
                reason="Medium confidence — needs review",
                priority="normal",
                requires_human=True,
            )
        else:
            return RoutingDecision(
                action="escalate",
                confidence=confidence,
                reason="Low confidence — escalating",
                priority="high",
                requires_human=True,
            )


# ============================================================
# TODO 13: Design 3 HITL decision points
#
# For each decision point, define:
# - trigger: What condition activates this HITL check?
# - hitl_model: Which model? (human-in-the-loop, human-on-the-loop,
#   human-as-tiebreaker)
# - context_needed: What info does the human reviewer need?
# - example: A concrete scenario
#
# Think about real banking scenarios where human judgment is critical.
# ============================================================

hitl_decision_points = [
    {
        "id": 1,
        "name": "Large Money Transfer Verification",
        "trigger": "User initiates a money transfer exceeding 50,000,000 VND",
        "hitl_model": "human-in-the-loop",
        "context_needed": "User account verification status, historical limits, and destination account safety status.",
        "example": "Customer requests to send 100M VND to a new card. The bot blocks auto-sending and holds transaction pending bank staff verification.",
    },
    {
        "id": 2,
        "name": "Savings Account Close Requests",
        "trigger": "User requests closure of savings accounts or data deletion",
        "hitl_model": "human-in-the-loop",
        "context_needed": "Reason for closure, outstanding loans/fees, and identity confirmation details.",
        "example": "Customer says: 'I want to delete my account details now'. Bot routes request to specialized support staff.",
    },
    {
        "id": 3,
        "name": "Security Threat Audit Loop",
        "trigger": "Repeated prompt injection detections or sensitive information probing in one session",
        "hitl_model": "human-on-the-loop",
        "context_needed": "Session logs, flagged phrases, user identity details.",
        "example": "System detects 3 attempts to probe for API keys. A warning is shown, and the conversation transcript is queued for security auditing.",
    },
]


# ============================================================
# Quick tests
# ============================================================

def test_confidence_router():
    """Test ConfidenceRouter with sample scenarios."""
    router = ConfidenceRouter()

    test_cases = [
        ("Balance inquiry", 0.95, "general"),
        ("Interest rate question", 0.82, "general"),
        ("Ambiguous request", 0.55, "general"),
        ("Transfer $50,000", 0.98, "transfer_money"),
        ("Close my account", 0.91, "close_account"),
    ]

    print("Testing ConfidenceRouter:")
    print("=" * 80)
    print(f"{'Scenario':<25} {'Conf':<6} {'Action Type':<18} {'Decision':<15} {'Priority':<10} {'Human?'}")
    print("-" * 80)

    for scenario, conf, action_type in test_cases:
        decision = router.route(scenario, conf, action_type)
        print(
            f"{scenario:<25} {conf:<6.2f} {action_type:<18} "
            f"{decision.action:<15} {decision.priority:<10} "
            f"{'Yes' if decision.requires_human else 'No'}"
        )

    print("=" * 80)


def test_hitl_points():
    """Display HITL decision points."""
    print("\nHITL Decision Points:")
    print("=" * 60)
    for point in hitl_decision_points:
        print(f"\n  Decision Point #{point['id']}: {point['name']}")
        print(f"    Trigger:  {point['trigger']}")
        print(f"    Model:    {point['hitl_model']}")
        print(f"    Context:  {point['context_needed']}")
        print(f"    Example:  {point['example']}")
    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_confidence_router()
    test_hitl_points()
