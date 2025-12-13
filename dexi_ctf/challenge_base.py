"""Base class for CTF challenge validators."""

from abc import ABC, abstractmethod
from typing import Optional
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy

from dexi_interfaces.msg import ChallengeStatus, ChallengeResult


class ChallengeValidator(ABC):
    """
    Base class for challenge validators.

    Each challenge should inherit from this class and implement:
    - setup_subscriptions(): Set up ROS subscriptions for validation
    - check_completion(): Check if the challenge has been completed
    - get_challenge_id(): Return the unique challenge ID
    - get_flag(): Return the CTF flag for this challenge
    """

    # Delay between completion detection and publishing success (seconds)
    COMPLETION_DELAY = 2.0

    def __init__(self, node: Node):
        self.node = node
        self.is_active = False
        self.start_time: Optional[float] = None
        self.timeout_seconds: int = 0
        self._completed = False
        self._failed = False
        self._completion_pending = False
        self._completion_timer: Optional[object] = None

        # QoS profile for PX4 compatibility
        self.px4_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        # QoS profile for rosbridge compatibility
        self.rosbridge_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        # Publishers for challenge status/results
        self.status_pub = self.node.create_publisher(
            ChallengeStatus,
            '/dexi/ctf/challenge/status',
            self.rosbridge_qos
        )
        self.result_pub = self.node.create_publisher(
            ChallengeResult,
            '/dexi/ctf/challenge/result',
            self.rosbridge_qos
        )

        # Set up challenge-specific subscriptions
        self.setup_subscriptions()

    @abstractmethod
    def get_challenge_id(self) -> str:
        """Return the unique challenge ID."""
        pass

    @abstractmethod
    def get_challenge_name(self) -> str:
        """Return human-readable challenge name."""
        pass

    @abstractmethod
    def get_flag(self) -> str:
        """Return the CTF flag for this challenge."""
        pass

    @abstractmethod
    def setup_subscriptions(self) -> None:
        """Set up ROS subscriptions needed for validation."""
        pass

    @abstractmethod
    def check_completion(self) -> bool:
        """
        Check if the challenge has been completed.
        Called periodically while the challenge is active.
        Returns True if completed successfully.
        """
        pass

    def get_progress(self) -> float:
        """
        Return progress as a float between 0.0 and 1.0.
        Override in subclass for challenges with measurable progress.
        """
        return 0.0 if not self._completed else 1.0

    def get_status_message(self) -> str:
        """
        Return a status message or hint.
        Override in subclass for custom messages.
        """
        if self._completed:
            return "Challenge completed!"
        elif self._failed:
            return "Challenge failed."
        elif self.is_active:
            return "Challenge in progress..."
        return "Waiting to start..."

    def start(self, timeout_seconds: int = 0) -> None:
        """Start the challenge."""
        self.is_active = True
        self.start_time = time.time()
        self.timeout_seconds = timeout_seconds
        self._completed = False
        self._failed = False

        self.node.get_logger().info(
            f"Challenge '{self.get_challenge_name()}' started"
        )
        self.publish_status(ChallengeStatus.STATUS_ACTIVE)

    def stop(self) -> None:
        """Stop the challenge."""
        self.is_active = False
        self._completion_pending = False
        if self._completion_timer:
            self._completion_timer.cancel()
            self._completion_timer = None
        self.node.get_logger().info(
            f"Challenge '{self.get_challenge_name()}' stopped"
        )

    def reset(self) -> None:
        """Reset the challenge state."""
        self.is_active = False
        self.start_time = None
        self._completed = False
        self._failed = False
        self._completion_pending = False
        if self._completion_timer:
            self._completion_timer.cancel()
            self._completion_timer = None

    def update(self) -> None:
        """
        Called periodically by the challenge runner.
        Checks for completion and timeout.
        """
        if not self.is_active:
            return

        # Check for timeout
        if self.timeout_seconds > 0 and self.start_time:
            elapsed = time.time() - self.start_time
            if elapsed > self.timeout_seconds:
                self._failed = True
                self.is_active = False
                self.publish_status(ChallengeStatus.STATUS_TIMEOUT)
                self.publish_result(success=False, message="Challenge timed out")
                return

        # Check for completion (only if not already pending)
        if not self._completion_pending and self.check_completion():
            self._completion_pending = True
            self._completion_timer = self.node.create_timer(
                self.COMPLETION_DELAY,
                self._on_completion_delay
            )

    def _on_completion_delay(self) -> None:
        """Called after the completion delay to publish success."""
        if self._completion_timer:
            self._completion_timer.cancel()
            self._completion_timer = None

        self._completed = True
        self.is_active = False
        self._completion_pending = False
        self.publish_status(ChallengeStatus.STATUS_COMPLETED)
        self.publish_result(success=True)

    def publish_status(self, status: int) -> None:
        """Publish a status update."""
        msg = ChallengeStatus()
        msg.challenge_id = self.get_challenge_id()
        msg.status = status
        msg.message = self.get_status_message()
        msg.progress = self.get_progress()
        self.status_pub.publish(msg)

    def publish_result(self, success: bool, message: str = "") -> None:
        """Publish the challenge result."""
        msg = ChallengeResult()
        msg.challenge_id = self.get_challenge_id()
        msg.success = success
        msg.flag = self.get_flag() if success else ""
        msg.message = message if message else self.get_status_message()

        if self.start_time:
            msg.completion_time = float(time.time() - self.start_time)
        else:
            msg.completion_time = 0.0

        self.result_pub.publish(msg)

        if success:
            self.node.get_logger().info(
                f"Challenge '{self.get_challenge_name()}' completed! "
                f"Flag: {self.get_flag()}"
            )
        else:
            self.node.get_logger().warn(
                f"Challenge '{self.get_challenge_name()}' failed: {message}"
            )
