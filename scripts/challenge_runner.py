#!/usr/bin/env python3
"""
Challenge Runner Node

This node manages CTF challenges:
- Listens for challenge start requests
- Loads and runs the appropriate challenge validator
- Publishes status updates and results
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy

from dexi_ctf.msg import ChallengeStart, ChallengeStatus, ChallengeResult
from dexi_ctf.challenge_base import ChallengeValidator

# Import all challenge validators
from dexi_ctf.validators import TakeoffChallenge


class ChallengeRunnerNode(Node):
    """ROS2 Node that manages CTF challenges."""

    # Registry of available challenges
    CHALLENGE_REGISTRY = {
        'takeoff_basic': TakeoffChallenge,
    }

    def __init__(self):
        super().__init__('challenge_runner')

        # Declare parameters
        self.declare_parameter('update_rate', 10.0)  # Hz

        self._active_challenge: ChallengeValidator = None
        self._update_rate = self.get_parameter('update_rate').value

        # QoS for reliable communication with GUI
        reliable_qos = QoSProfile(
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST,
            depth=10
        )

        # Subscribe to challenge start requests
        self.create_subscription(
            ChallengeStart,
            '/dexi/ctf/challenge/start',
            self._challenge_start_callback,
            reliable_qos
        )

        # Publisher for status updates (also used by individual challenges)
        self._status_pub = self.create_publisher(
            ChallengeStatus,
            '/dexi/ctf/challenge/status',
            reliable_qos
        )

        # Publisher for results (also used by individual challenges)
        self._result_pub = self.create_publisher(
            ChallengeResult,
            '/dexi/ctf/challenge/result',
            reliable_qos
        )

        # Timer for periodic updates
        self._update_timer = self.create_timer(
            1.0 / self._update_rate,
            self._update_callback
        )

        self.get_logger().info('Challenge Runner initialized')
        self.get_logger().info(
            f'Available challenges: {list(self.CHALLENGE_REGISTRY.keys())}'
        )

    def _challenge_start_callback(self, msg: ChallengeStart) -> None:
        """Handle challenge start requests."""
        challenge_id = msg.challenge_id

        self.get_logger().info(
            f'Received start request for challenge: {challenge_id}'
        )

        # Stop any active challenge
        if self._active_challenge:
            self._active_challenge.stop()
            self._active_challenge = None

        # Look up the challenge
        if challenge_id not in self.CHALLENGE_REGISTRY:
            self.get_logger().error(f'Unknown challenge: {challenge_id}')
            # Publish error result
            result = ChallengeResult()
            result.challenge_id = challenge_id
            result.success = False
            result.flag = ''
            result.message = f'Unknown challenge: {challenge_id}'
            result.completion_time = 0.0
            self._result_pub.publish(result)
            return

        # Create and start the challenge
        challenge_class = self.CHALLENGE_REGISTRY[challenge_id]
        self._active_challenge = challenge_class(self)
        self._active_challenge.start(timeout_seconds=msg.timeout_seconds)

    def _update_callback(self) -> None:
        """Periodic update for active challenge."""
        if self._active_challenge and self._active_challenge.is_active:
            self._active_challenge.update()

            # Publish periodic status update
            status = ChallengeStatus()
            status.challenge_id = self._active_challenge.get_challenge_id()
            status.status = ChallengeStatus.STATUS_ACTIVE
            status.message = self._active_challenge.get_status_message()
            status.progress = self._active_challenge.get_progress()
            self._status_pub.publish(status)


def main(args=None):
    rclpy.init(args=args)
    node = ChallengeRunnerNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
