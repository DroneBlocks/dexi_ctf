"""Takeoff Challenge Validator.

This challenge validates that the drone has successfully taken off.
Success criteria: The vehicle is armed AND not landed.
"""

from rclpy.node import Node
from px4_msgs.msg import VehicleStatus, VehicleLandDetected

from dexi_ctf.challenge_base import ChallengeValidator


class TakeoffChallenge(ChallengeValidator):
    """
    Challenge: Successfully take off the drone.

    The challenge is completed when:
    1. The vehicle is armed (arming_state == ARMED)
    2. The vehicle is not landed (landed == False)
    """

    CHALLENGE_ID = "takeoff_basic"
    CHALLENGE_NAME = "Basic Takeoff"
    FLAG = "CTF{first_flight_success}"

    def __init__(self, node: Node, flag: str = None):
        self._is_armed = False
        self._is_landed = True
        self._vehicle_status_received = False
        self._land_detected_received = False

        # Allow flag override from config
        self._flag = flag if flag else self.FLAG

        super().__init__(node)

    def get_challenge_id(self) -> str:
        return self.CHALLENGE_ID

    def get_challenge_name(self) -> str:
        return self.CHALLENGE_NAME

    def get_flag(self) -> str:
        return self._flag

    def setup_subscriptions(self) -> None:
        """Subscribe to vehicle status and land detection topics."""
        self.node.create_subscription(
            VehicleStatus,
            '/fmu/out/vehicle_status',
            self._vehicle_status_callback,
            self.px4_qos
        )

        self.node.create_subscription(
            VehicleLandDetected,
            '/fmu/out/vehicle_land_detected',
            self._land_detected_callback,
            self.px4_qos
        )

    def _vehicle_status_callback(self, msg: VehicleStatus) -> None:
        """Handle vehicle status updates."""
        self._vehicle_status_received = True
        self._is_armed = msg.arming_state == VehicleStatus.ARMING_STATE_ARMED

    def _land_detected_callback(self, msg: VehicleLandDetected) -> None:
        """Handle land detection updates."""
        self._land_detected_received = True
        self._is_landed = msg.landed

    def check_completion(self) -> bool:
        """Check if drone has taken off (armed and not landed)."""
        if not self._vehicle_status_received or not self._land_detected_received:
            return False

        return self._is_armed and not self._is_landed

    def get_progress(self) -> float:
        """Return progress based on current state."""
        if self._is_armed and not self._is_landed:
            return 1.0
        elif self._is_armed:
            return 0.5
        return 0.0

    def get_status_message(self) -> str:
        """Return helpful status messages."""
        if not self._vehicle_status_received or not self._land_detected_received:
            return "Waiting for vehicle data..."

        if self._is_armed and not self._is_landed:
            return "Takeoff successful!"
        elif self._is_armed and self._is_landed:
            return "Armed! Now take off..."
        else:
            return "Arm the drone and take off"
