"""Reproducible FR3 + Franka Hand MoveIt launch using safe fake hardware."""

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    """Launch the official FR3 MoveIt configuration without a physical robot."""
    fr3_moveit_launch = os.path.join(
        get_package_share_directory("franka_fr3_moveit_config"),
        "launch",
        "moveit.launch.py",
    )

    return LaunchDescription(
        [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(fr3_moveit_launch),
                launch_arguments={
                    "robot_ip": "dont-care",
                    "use_fake_hardware": "true",
                    "load_gripper": "true",
                    "ee_id": "franka_hand",
                    "fake_sensor_commands": "false",
                }.items(),
            ),
        ]
    )
