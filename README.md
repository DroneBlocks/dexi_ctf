# Dexi CTF - Capture The Flag Challenges for Drone Programming

A ROS2 package that provides CTF-style challenges for learning drone programming with DroneBlocks.

## Overview

This package provides a framework for creating and running programming challenges for the Dexi drone simulator. Each challenge has:
- A **validator** that monitors ROS topics to detect success conditions
- A **flag** that is revealed when the challenge is completed
- **Status updates** so the GUI can show progress

## Architecture

```
┌─────────────────┐     /dexi/ctf/challenge/start     ┌──────────────────┐
│  DroneBlocks    │ ─────────────────────────────────▶│ Challenge Runner │
│      GUI        │                                    │      Node        │
│                 │◀──────────────────────────────────│                  │
└─────────────────┘   /dexi/ctf/challenge/result      └──────────────────┘
                                                               │
                                                               │ monitors
                                                               ▼
                                                      ┌──────────────────┐
                                                      │   PX4 Topics     │
                                                      │ /fmu/out/...     │
                                                      └──────────────────┘
```

## ROS Topics

### Input
- `/dexi/ctf/challenge/start` (ChallengeStart) - Start a challenge by ID

### Output
- `/dexi/ctf/challenge/status` (ChallengeStatus) - Progress updates
- `/dexi/ctf/challenge/result` (ChallengeResult) - Final result with flag

## Message Types

### ChallengeStart
```
string challenge_id      # Unique identifier for the challenge
string challenge_name    # Human-readable name
uint32 timeout_seconds   # Time limit (0 = no timeout)
```

### ChallengeStatus
```
string challenge_id
uint8 status            # PENDING=0, ACTIVE=1, COMPLETED=2, FAILED=3, TIMEOUT=4
string message          # Status message or hint
float32 progress        # 0.0 - 1.0
```

### ChallengeResult
```
string challenge_id
bool success
string flag             # The CTF flag (only on success)
string message
float32 completion_time # Seconds to complete
```

## Available Challenges

| ID | Name | Description | Difficulty |
|----|------|-------------|------------|
| `takeoff_basic` | Basic Takeoff | Arm the drone and take off | Easy |

## Creating New Challenges

1. Create a new validator in `dexi_ctf/validators/`:

```python
from dexi_ctf.challenge_base import ChallengeValidator

class MyChallenge(ChallengeValidator):
    CHALLENGE_ID = "my_challenge"
    CHALLENGE_NAME = "My Challenge"
    FLAG = "CTF{my_flag}"

    def get_challenge_id(self) -> str:
        return self.CHALLENGE_ID

    def get_challenge_name(self) -> str:
        return self.CHALLENGE_NAME

    def get_flag(self) -> str:
        return self.FLAG

    def setup_subscriptions(self) -> None:
        # Subscribe to topics you need to monitor
        pass

    def check_completion(self) -> bool:
        # Return True when challenge is complete
        return False
```

2. Register in `scripts/challenge_runner.py`:

```python
from dexi_ctf.validators import MyChallenge

CHALLENGE_REGISTRY = {
    'my_challenge': MyChallenge,
    # ...
}
```

3. Add to `config/challenges.yaml` for metadata.

## Building

```bash
cd dexi_ws
colcon build --packages-select dexi_ctf
source install/setup.bash
```

## Running

```bash
ros2 launch dexi_ctf challenge_runner.launch.py
```

## Testing a Challenge

Start a challenge from command line:
```bash
ros2 topic pub --once /dexi/ctf/challenge/start dexi_ctf/msg/ChallengeStart \
  "{challenge_id: 'takeoff_basic', challenge_name: 'Basic Takeoff', timeout_seconds: 60}"
```

Monitor results:
```bash
ros2 topic echo /dexi/ctf/challenge/result
```

## License

MIT License - DroneBlocks
