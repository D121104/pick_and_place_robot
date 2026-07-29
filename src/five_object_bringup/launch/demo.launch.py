"""Launch Gazebo world plus the safe, dry-run task workflow."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    bringup_share = get_package_share_directory("five_object_bringup")
    gazebo_share = get_package_share_directory("five_object_gazebo")
    task_share = get_package_share_directory("five_object_task")
    world = os.path.join(gazebo_share, "worlds", "pick_place_world.sdf")
    params = os.path.join(bringup_share, "config", "demo_params.yaml")
    objects_file = os.path.join(task_share, "config", "objects.yaml")
    gazebo_launch = os.path.join(get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")
    return LaunchDescription([
        DeclareLaunchArgument("start_gazebo", default_value="true"),
        DeclareLaunchArgument("dry_run", default_value="true", description="Must be false only after a validated robot adapter is supplied."),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(gazebo_launch), condition=IfCondition(LaunchConfiguration("start_gazebo")), launch_arguments={"gz_args": ["-r ", world]}.items()),
        Node(package="five_object_task", executable="task_manager", name="task_manager", output="screen", parameters=[params, {"objects_file": objects_file, "dry_run": LaunchConfiguration("dry_run")}]),
    ])
