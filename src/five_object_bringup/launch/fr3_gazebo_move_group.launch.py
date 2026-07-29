"""Start FR3 Gazebo and MoveIt move_group without commanding robot motion.

This launch combines the validated effort trajectory-controller prerequisite
with Franka's official FR3 MoveIt planning configuration. It intentionally
starts no task executor and sends no action goal.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import GroupAction, IncludeLaunchDescription
from launch_ros.actions import SetParameter
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    """Expose planning and execution interfaces while keeping execution idle."""
    bringup_share = get_package_share_directory("five_object_bringup")
    moveit_share = get_package_share_directory("franka_fr3_moveit_config")

    gazebo_controller_launch = os.path.join(
        bringup_share, "launch", "fr3_gazebo_trajectory_controller.launch.py"
    )
    move_group_launch = os.path.join(moveit_share, "launch", "move_group.launch.py")

    return LaunchDescription(
        [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(gazebo_controller_launch)
            ),
            GroupAction(
                [
                    # Gazebo stamps joint states from /clock. Keep MoveIt on the
                    # same clock so its current-state monitor accepts them.
                    SetParameter(name="use_sim_time", value=True),
                    IncludeLaunchDescription(
                        PythonLaunchDescriptionSource(move_group_launch),
                        launch_arguments={
                            "robot_ip": "dont-care",
                            "load_gripper": "true",
                            "use_fake_hardware": "false",
                            "fake_sensor_commands": "false",
                            "namespace": "",
                            "arm_prefix": "",
                        }.items(),
                    ),
                ]
            ),
        ]
    )
