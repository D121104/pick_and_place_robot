"""Plan a collision-checked FR3 pre-grasp trajectory without executing it.

This node validates that ``red_cube`` is present in MoveIt's internal planning
scene, then requests a Cartesian pre-grasp plan through ``/move_action``.  The
request explicitly uses ``planning_options.plan_only = True``.  It never calls
an execution action, a controller action, a gripper action, or any attach API.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import rclpy
import yaml
from geometry_msgs.msg import Pose
from moveit_msgs.action import MoveGroup
from moveit_msgs.msg import (
    BoundingVolume,
    Constraints,
    MoveItErrorCodes,
    OrientationConstraint,
    PlanningSceneComponents,
    PositionConstraint,
)
from moveit_msgs.srv import GetPlanningScene
from rclpy.action import ActionClient
from rclpy.node import Node
from shape_msgs.msg import SolidPrimitive


PLANNING_FRAME = "base"


@dataclass(frozen=True)
class PreGraspTarget:
    """A collision-checked Cartesian target above the selected object's top."""

    object_name: str
    frame_id: str
    position: tuple[float, float, float]
    orientation: tuple[float, float, float, float]


class RedCubePlanOnly(Node):
    """Request one safe, planning-only pre-grasp trajectory for the FR3 arm."""

    def __init__(self) -> None:
        super().__init__("red_cube_plan_only")
        self.declare_parameter("objects_file", "")
        self.declare_parameter("planning_group", "fr3_arm")
        self.declare_parameter("tcp_link", "fr3_hand_tcp")
        self.declare_parameter("planning_time_sec", 10.0)
        self.declare_parameter("service_timeout_sec", 20.0)
        self.declare_parameter("action_timeout_sec", 30.0)

        self._scene_client = self.create_client(GetPlanningScene, "/get_planning_scene")
        self._move_group_client = ActionClient(self, MoveGroup, "/move_action")
        self._target = self._load_target(Path(str(self.get_parameter("objects_file").value)))

    @staticmethod
    def _load_target(objects_file: Path) -> PreGraspTarget:
        """Load red-cube geometry and derive a vertical pre-grasp pose."""
        if not objects_file.is_file():
            raise FileNotFoundError(f"objects_file not found: {objects_file}")

        data: dict[str, Any] = yaml.safe_load(objects_file.read_text(encoding="utf-8")) or {}
        red_cube = next(
            (item for item in data.get("objects", []) if item.get("model_name") == "red_cube"),
            None,
        )
        if red_cube is None:
            raise ValueError("objects_file does not define model_name 'red_cube'")
        if red_cube.get("shape") != "box" or len(red_cube.get("dimensions", [])) != 3:
            raise ValueError("red_cube must be a box with three dimensions")

        pick_pose = red_cube["pick_pose"]
        cube_height = float(red_cube["dimensions"][2])
        approach = float(red_cube["approach_distance"])
        x, y, center_z = (float(value) for value in pick_pose["position"])
        # The cube pose is its center. Stay one full approach distance above its top.
        pre_grasp_z = center_z + cube_height / 2.0 + approach
        return PreGraspTarget(
            object_name="red_cube",
            frame_id=str(pick_pose["frame_id"]),
            position=(x, y, pre_grasp_z),
            # Collision-aware IK validates this quarter-turn about Y for the
            # configured FR3 TCP above the red cube.
            orientation=(0.0, 0.7071068, 0.0, 0.7071068),
        )

    @staticmethod
    def _pose(target: PreGraspTarget) -> Pose:
        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = target.position
        pose.orientation.x, pose.orientation.y, pose.orientation.z, pose.orientation.w = target.orientation
        return pose

    def _wait_for_service(self) -> bool:
        timeout = float(self.get_parameter("service_timeout_sec").value)
        if not self._scene_client.wait_for_service(timeout_sec=timeout):
            self.get_logger().error("Timed out waiting for /get_planning_scene")
            return False
        return True

    def _get_scene_robot_state(self):
        request = GetPlanningScene.Request()
        request.components.components = (
            PlanningSceneComponents.WORLD_OBJECT_GEOMETRY
            | PlanningSceneComponents.ROBOT_STATE
        )
        future = self._scene_client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=float(self.get_parameter("service_timeout_sec").value))
        if not future.done() or future.exception() is not None:
            self.get_logger().error(f"Failed to obtain PlanningScene: {future.exception() if future.done() else 'timeout'}")
            return None

        scene = future.result().scene
        object_ids = {item.id for item in scene.world.collision_objects}
        self.get_logger().info(f"MoveIt PlanningScene objects: {sorted(object_ids)}")
        if self._target.object_name not in object_ids:
            self.get_logger().error("MoveIt PlanningScene does not contain red_cube")
            return None
        if not scene.robot_state.joint_state.name:
            self.get_logger().error("MoveIt PlanningScene has no current joint state")
            return None
        return scene.robot_state

    def _goal_constraints(self) -> Constraints:
        target_pose = self._pose(self._target)
        tcp_link = str(self.get_parameter("tcp_link").value)

        position_region = BoundingVolume()
        sphere = SolidPrimitive()
        sphere.type = SolidPrimitive.SPHERE
        sphere.dimensions = [0.01]
        position_region.primitives = [sphere]
        position_region.primitive_poses = [target_pose]

        position = PositionConstraint()
        position.header.frame_id = PLANNING_FRAME
        position.link_name = tcp_link
        position.constraint_region = position_region
        position.weight = 1.0

        orientation = OrientationConstraint()
        orientation.header.frame_id = PLANNING_FRAME
        orientation.link_name = tcp_link
        orientation.orientation = target_pose.orientation
        orientation.absolute_x_axis_tolerance = 0.10
        orientation.absolute_y_axis_tolerance = 0.10
        orientation.absolute_z_axis_tolerance = 0.10
        orientation.weight = 1.0

        constraints = Constraints()
        constraints.name = "red_cube_pre_grasp"
        constraints.position_constraints = [position]
        constraints.orientation_constraints = [orientation]
        return constraints

    def run(self) -> bool:
        """Validate the scene and obtain a plan-only trajectory from MoveIt."""
        if not self._wait_for_service():
            return False
        current_robot_state = self._get_scene_robot_state()
        if current_robot_state is None:
            return False

        action_timeout = float(self.get_parameter("action_timeout_sec").value)
        if not self._move_group_client.wait_for_server(timeout_sec=action_timeout):
            self.get_logger().error("Timed out waiting for /move_action")
            return False

        goal = MoveGroup.Goal()
        goal.request.group_name = str(self.get_parameter("planning_group").value)
        goal.request.num_planning_attempts = 3
        goal.request.allowed_planning_time = float(self.get_parameter("planning_time_sec").value)
        goal.request.max_velocity_scaling_factor = 0.10
        goal.request.max_acceleration_scaling_factor = 0.10
        # MoveGroup otherwise interprets an empty start_state as its default
        # pose. Supply the synchronized Gazebo state from MoveIt's own scene.
        goal.request.start_state = current_robot_state
        goal.request.start_state.is_diff = True
        goal.request.goal_constraints = [self._goal_constraints()]
        goal.planning_options.plan_only = True
        goal.planning_options.look_around = False
        goal.planning_options.replan = False

        self.get_logger().info(
            "Sending PLAN-ONLY request for fr3_hand_tcp above red_cube; no execution API is called"
        )
        send_future = self._move_group_client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_future, timeout_sec=action_timeout)
        if not send_future.done() or send_future.exception() is not None:
            self.get_logger().error(f"Could not send MoveGroup goal: {send_future.exception() if send_future.done() else 'timeout'}")
            return False

        goal_handle = send_future.result()
        if not goal_handle.accepted:
            self.get_logger().error("MoveGroup rejected the plan-only goal")
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future, timeout_sec=action_timeout)
        if not result_future.done() or result_future.exception() is not None:
            self.get_logger().error(f"MoveGroup result unavailable: {result_future.exception() if result_future.done() else 'timeout'}")
            return False

        result = result_future.result().result
        if result.error_code.val != MoveItErrorCodes.SUCCESS:
            self.get_logger().error(f"Plan-only request failed with MoveIt error code {result.error_code.val}")
            return False

        points = len(result.planned_trajectory.joint_trajectory.points)
        if points == 0:
            self.get_logger().error("MoveIt reported success but returned an empty joint trajectory")
            return False
        self.get_logger().info(f"Plan-only request succeeded with {points} trajectory points; nothing was executed")
        return True


def main() -> None:
    rclpy.init()
    node = RedCubePlanOnly()
    try:
        if not node.run():
            raise RuntimeError("red_cube plan-only validation failed")
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
