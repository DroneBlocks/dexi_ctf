"""Arm Challenge Validator.

This challenge validates that the drone has been successfully armed.
Success criteria: The vehicle arming_state changes to ARMED.
"""

from rclpy.node import Node
from px4_msgs.msg import VehicleStatus

from dexi_ctf.challenge_base import ChallengeValidator


class ArmChallenge(ChallengeValidator):
    """
    Challenge: Arm the drone.

    The challenge is completed when:
    1. The vehicle arming_state == ARMING_STATE_ARMED (2)
    """

    CHALLENGE_ID = "arm_basic"
    CHALLENGE_NAME = "Arm the Drone"
    FLAG = "CTF{armed_and_ready}"
    POINTS = 50

    # PX4 arming states
    ARMING_STATE_DISARMED = 1
    ARMING_STATE_ARMED = 2

    def __init__(self, node: Node, flag: str = None):
        self._arming_state = self.ARMING_STATE_DISARMED
        self._status_received = False

        # Allow config overrides
        self._flag = flag if flag else self.FLAG

        super().__init__(node)

    def get_challenge_id(self) -> str:
        return self.CHALLENGE_ID

    def get_challenge_name(self) -> str:
        return self.CHALLENGE_NAME

    def get_flag(self) -> str:
        return self._flag

    def setup_subscriptions(self) -> None:
        """Subscribe to vehicle status topic."""
        self.node.create_subscription(
            VehicleStatus,
            '/fmu/out/vehicle_status_v1',
            self._status_callback,
            self.px4_qos
        )

    def _status_callback(self, msg: VehicleStatus) -> None:
        """Handle status updates."""
        self._status_received = True
        self._arming_state = msg.arming_state

    def check_completion(self) -> bool:
        """Check if drone has been armed."""
        if not self._status_received:
            return False

        return self._arming_state == self.ARMING_STATE_ARMED

    def get_progress(self) -> float:
        """Return progress (0 or 1 for arm challenge)."""
        if not self._status_received:
            return 0.0
        return 1.0 if self._arming_state == self.ARMING_STATE_ARMED else 0.0

    def get_status_message(self) -> str:
        """Return helpful status messages."""
        if not self._status_received:
            return "Waiting for vehicle status..."

        if self._arming_state == self.ARMING_STATE_ARMED:
            return "Drone armed successfully!"
        else:
            return "Drone is disarmed. Use the Arm block to arm the drone."
