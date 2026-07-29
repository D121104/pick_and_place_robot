"""Start FR3 Gazebo with a MoveIt-compatible arm controller.

The base Gazebo launch first activates Franka's position demo controller. This
launch waits for it, registers the trajectory-controller type with
controller_manager, and atomically switches the arm to the effort-based
JointTrajectoryController. It never sends a trajectory goal.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    """Launch Gazebo and expose, but do not command, FollowJointTrajectory."""
    bringup_share = get_package_share_directory("five_object_bringup")
    gazebo_launch = os.path.join(bringup_share, "launch", "fr3_gazebo.launch.py")
    controller_file = os.path.join(
        bringup_share, "config", "fr3_gazebo_trajectory_controllers.yaml"
    )

    activate_trajectory_controller = ExecuteProcess(
        cmd=[
            "bash",
            "-lc",
            "set -eo pipefail; "
            "for _ in $(seq 1 60); do "
            "controllers=$(timeout 5 ros2 control list_controllers "
            "-c /controller_manager 2>/dev/null || true); "
            "if printf '%s\\n' \"$controllers\" | "
            "grep -q '^joint_position_example_controller .* active$'; then break; fi; "
            "sleep 1; "
            "done; "
            "printf '%s\\n' \"$controllers\" | "
            "grep -q '^joint_position_example_controller .* active$'; "
            "ros2 param set /controller_manager fr3_arm_controller.type "
            "joint_trajectory_controller/JointTrajectoryController; "
            f"ros2 run controller_manager spawner fr3_arm_controller "
            f"--controller-manager /controller_manager --param-file {controller_file} "
            "--inactive; "
            "ros2 control switch_controllers -c /controller_manager "
            "--deactivate joint_position_example_controller "
            "--activate fr3_arm_controller --strict",
        ],
        output="screen",
    )

    return LaunchDescription(
        [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(gazebo_launch),
                launch_arguments={
                    "run_task_manager": "false",
                    "rviz": "false",
                }.items(),
            ),
            activate_trajectory_controller,
        ]
    )
