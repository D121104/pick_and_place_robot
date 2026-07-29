"""Publish the Gazebo table and five objects as a MoveIt PlanningScene diff.

The official FR3 MoveIt model uses ``base`` as its planning frame. Gazebo places
that base at the world origin, so profile coordinates expressed for
``fr3_link0`` are published in ``base`` without a numeric transform.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import rclpy
import yaml
from geometry_msgs.msg import Pose
from moveit_msgs.msg import CollisionObject, PlanningScene
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from shape_msgs.msg import SolidPrimitive


TABLE_ID = "work_table"
PLANNING_FRAME = "base"
# Keep the table's rear edge at x=0.50 m so the simulated FR3 home state is
# collision-free while retaining a reachable workspace for all five objects.
TABLE_DIMENSIONS = (1.0, 0.7, 0.7)
TABLE_POSITION = (1.0, 0.0, 0.35)


class SceneManager(Node):
    """Publish a complete, deterministic PlanningScene diff once."""

    def __init__(self) -> None:
        super().__init__("scene_manager")
        self.declare_parameter("objects_file", "")
        self.declare_parameter("publish_delay_sec", 1.0)
        self.declare_parameter("planning_scene_topic", "/planning_scene")

        objects_file = Path(str(self.get_parameter("objects_file").value))
        topic = str(self.get_parameter("planning_scene_topic").value)
        scene_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self._publisher = self.create_publisher(PlanningScene, topic, scene_qos)
        self._scene = self._build_scene(objects_file)
        self.completed = False
        delay = float(self.get_parameter("publish_delay_sec").value)
        self._timer = self.create_timer(delay, self._publish_scene)
        self.get_logger().info(
            f"Prepared PlanningScene with {len(self._scene.world.collision_objects)} collision objects"
        )

    @staticmethod
    def _pose(position: list[float] | tuple[float, ...], orientation: list[float]) -> Pose:
        pose = Pose()
        pose.position.x, pose.position.y, pose.position.z = (float(value) for value in position)
        pose.orientation.x, pose.orientation.y, pose.orientation.z, pose.orientation.w = (
            float(value) for value in orientation
        )
        return pose

    @staticmethod
    def _primitive(shape: str, dimensions: list[float]) -> SolidPrimitive:
        primitive = SolidPrimitive()
        if shape == "box":
            if len(dimensions) != 3:
                raise ValueError("box dimensions must be [x, y, z]")
            primitive.type = SolidPrimitive.BOX
            primitive.dimensions = [float(value) for value in dimensions]
        elif shape == "cylinder":
            if len(dimensions) != 2:
                raise ValueError("cylinder dimensions must be [radius, height]")
            primitive.type = SolidPrimitive.CYLINDER
            primitive.dimensions = [float(dimensions[1]), float(dimensions[0])]
        elif shape == "sphere":
            if len(dimensions) != 1:
                raise ValueError("sphere dimensions must be [radius]")
            primitive.type = SolidPrimitive.SPHERE
            primitive.dimensions = [float(dimensions[0])]
        else:
            raise ValueError(f"unsupported collision shape: {shape}")
        return primitive

    @classmethod
    def _collision_object(cls, item: dict[str, Any]) -> CollisionObject:
        pose_data = item["pick_pose"]
        collision_object = CollisionObject()
        collision_object.id = str(item["model_name"])
        collision_object.header.frame_id = PLANNING_FRAME
        collision_object.operation = CollisionObject.ADD
        collision_object.primitives = [cls._primitive(str(item["shape"]), item["dimensions"])]
        collision_object.primitive_poses = [cls._pose(pose_data["position"], pose_data["orientation"])]
        return collision_object

    @classmethod
    def _build_scene(cls, objects_file: Path) -> PlanningScene:
        if not objects_file.is_file():
            raise FileNotFoundError(f"objects_file not found: {objects_file}")
        data = yaml.safe_load(objects_file.read_text(encoding="utf-8")) or {}
        objects = data.get("objects", [])
        if len(objects) != 5:
            raise ValueError(f"expected exactly five object profiles, got {len(objects)}")

        scene = PlanningScene()
        scene.is_diff = True
        table = CollisionObject()
        table.id = TABLE_ID
        table.header.frame_id = PLANNING_FRAME
        table.operation = CollisionObject.ADD
        table.primitives = [cls._primitive("box", list(TABLE_DIMENSIONS))]
        table.primitive_poses = [cls._pose(TABLE_POSITION, [0.0, 0.0, 0.0, 1.0])]
        scene.world.collision_objects = [table, *(cls._collision_object(item) for item in objects)]
        return scene

    def _publish_scene(self) -> None:
        self._publisher.publish(self._scene)
        self.get_logger().info(
            f"Published PlanningScene diff: {[obj.id for obj in self._scene.world.collision_objects]}"
        )


def main() -> None:
    rclpy.init()
    node = SceneManager()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
