"""Spawn FR3 + Franka Hand in the five-object Gazebo world.

The robot and ros2_control integration come from the official Franka Gazebo
bringup. The project task manager remains dry-run by default.
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """Launch the five-object world and one simulated FR3 with Franka Hand."""
    bringup_share = get_package_share_directory("five_object_bringup")
    gazebo_share = get_package_share_directory("five_object_gazebo")
    task_share = get_package_share_directory("five_object_task")
    franka_gazebo_share = get_package_share_directory("franka_gazebo_bringup")

    world = os.path.join(gazebo_share, "worlds", "pick_place_world.sdf")
    params = os.path.join(bringup_share, "config", "demo_params.yaml")
    objects_file = os.path.join(task_share, "config", "objects.yaml")
    official_launch = os.path.join(
        franka_gazebo_share,
        "launch",
        "gazebo_franka_arm_example_controller.launch.py",
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "run_task_manager",
                default_value="true",
                description="Run the project task workflow after Gazebo starts.",
            ),
            DeclareLaunchArgument(
                "dry_run",
                default_value="true",
                description="Keep true until a simulated MoveIt execution adapter is validated.",
            ),
            DeclareLaunchArgument(
                "rviz",
                default_value="false",
                description="Start the official Franka RViz visualization.",
            ),
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(official_launch),
                launch_arguments={
                    "robot_type": "fr3",
                    "load_gripper": "true",
                    "franka_hand": "franka_hand",
                    # This controller uses only joint position interfaces. The gravity
                    # controller requires TCP force interfaces that Gazebo Harmonic does
                    # not publish for the FR3 model.
                    "controller": "joint_position_example_controller",
                    # Server-only keeps the ros2_control plugin independent of a
                    # workstation OpenGL/EGL GUI session. Start a separate Gazebo GUI
                    # client only when interactive visualization is required.
                    "gz_args": f"-r -s {world}",
                    "rviz": LaunchConfiguration("rviz"),
                }.items(),
            ),
            Node(
                package="five_object_task",
                executable="scene_manager",
                name="scene_manager",
                output="screen",
                parameters=[{"objects_file": objects_file}],
            ),
            Node(
                package="five_object_task",
                executable="task_manager",
                name="task_manager",
                output="screen",
                condition=IfCondition(LaunchConfiguration("run_task_manager")),
                parameters=[
                    params,
                    {
                        "objects_file": objects_file,
                        "dry_run": LaunchConfiguration("dry_run"),
                    },
                ],
            ),
        ]
    )
