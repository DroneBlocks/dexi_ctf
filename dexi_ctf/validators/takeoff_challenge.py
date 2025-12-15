"""Takeoff Challenge Validator.

This challenge validates that the drone has successfully taken off.
Success criteria: The vehicle reaches an altitude of approximately 5 meters or above.
"""

from rclpy.node import Node
from px4_msgs.msg import VehicleLocalPosition

from dexi_ctf.challenge_base import ChallengeValidator


class TakeoffChallenge(ChallengeValidator):
    """
    Challenge: Successfully take off the drone to 5m altitude.

    The challenge is completed when:
    1. The vehicle reaches an altitude >= 4.9 meters (measured from -z in NED frame)
       (Using 4.9m threshold to account for floating point precision when targeting 5m)
    """

    CHALLENGE_ID = "takeoff_basic"
    CHALLENGE_NAME = "Takeoff to 5m"
    FLAG = "CTF{first_flight_success}"
    TARGET_ALTITUDE = 4.9  # meters (slightly under 5m to account for precision)

    def __init__(self, node: Node, flag: str = None, target_altitude: float = None):
        self._current_altitude = 0.0
        self._position_received = False

        # Allow config overrides
        self._flag = flag if flag else self.FLAG
        self._target_altitude = target_altitude if target_altitude else self.TARGET_ALTITUDE

        super().__init__(node)

    def get_challenge_id(self) -> str:
        return self.CHALLENGE_ID

    def get_challenge_name(self) -> str:
        return self.CHALLENGE_NAME

    def get_flag(self) -> str:
        return self._flag

    def setup_subscriptions(self) -> None:
        """Subscribe to vehicle local position topic."""
        self.node.create_subscription(
            VehicleLocalPosition,
            '/fmu/out/vehicle_local_position',
            self._position_callback,
            self.px4_qos
        )

    def _position_callback(self, msg: VehicleLocalPosition) -> None:
        """Handle position updates."""
        self._position_received = True
        # In NED frame, z is negative when above ground
        self._current_altitude = -msg.z

    def check_completion(self) -> bool:
        """Check if drone has reached target altitude."""
        if not self._position_received:
            return False

        return self._current_altitude >= self._target_altitude

    def get_progress(self) -> float:
        """Return progress based on current altitude."""
        if not self._position_received:
            return 0.0
        progress = self._current_altitude / self._target_altitude
        return min(1.0, max(0.0, progress))

    def get_status_message(self) -> str:
        """Return helpful status messages."""
        if not self._position_received:
            return "Waiting for position data..."

        if self._current_altitude >= self._target_altitude:
            return f"Takeoff successful! Altitude: {self._current_altitude:.1f}m"
        else:
            return f"Altitude: {self._current_altitude:.1f}m / {self._target_altitude:.1f}m"
