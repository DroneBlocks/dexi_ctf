"""Launch file for the CTF Challenge Runner."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """Generate launch description for challenge runner."""

    # Declare launch arguments
    update_rate_arg = DeclareLaunchArgument(
        'update_rate',
        default_value='10.0',
        description='Rate at which to check challenge status (Hz)'
    )

    # Challenge runner node
    challenge_runner_node = Node(
        package='dexi_ctf',
        executable='challenge_runner.py',
        name='challenge_runner',
        output='screen',
        parameters=[{
            'update_rate': LaunchConfiguration('update_rate'),
        }]
    )

    return LaunchDescription([
        update_rate_arg,
        challenge_runner_node,
    ])
