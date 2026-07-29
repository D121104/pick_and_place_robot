"""Safe, YAML-driven batch coordinator for the five-object demo.

The default dry-run mode never sends a robot motion or Gazebo attachment command.
Replace the guarded stage adapter with a validated MoveIt/MTC integration once the
robot-specific (Panda or FR3) simulation stack is available.
"""
from dataclasses import dataclass
from pathlib import Path
from time import monotonic, sleep
from typing import Any

import rclpy
import yaml
from rclpy.node import Node

STAGES = (
    "MOVE_TO_PRE_GRASP", "OPEN_GRIPPER", "APPROACH_OBJECT", "CLOSE_GRIPPER",
    "ATTACH_OBJECT", "LIFT_OBJECT", "MOVE_TO_PLACE", "LOWER_OBJECT",
    "OPEN_GRIPPER", "DETACH_OBJECT", "RETREAT", "RETURN_SAFE",
)


@dataclass(frozen=True)
class ObjectTask:
    object_id: str
    model_name: str
    pick_pose: dict[str, Any]
    place_pose: dict[str, Any]
    grasp_width: float
    approach_distance: float
    lift_distance: float


class TaskManager(Node):
    """Executes one object profile at a time and reports per-stage progress."""

    def __init__(self) -> None:
        super().__init__("task_manager")
        self.declare_parameter("objects_file", "")
        self.declare_parameter("dry_run", True)
        self.declare_parameter("max_attempts", 3)
        self.declare_parameter("stage_timeout_sec", 5.0)
        self._dry_run = bool(self.get_parameter("dry_run").value)
        self._max_attempts = int(self.get_parameter("max_attempts").value)
        self._stage_timeout = float(self.get_parameter("stage_timeout_sec").value)
        self._tasks = self._load(Path(str(self.get_parameter("objects_file").value)))
        self._started = False
        self.completed = False
        self.get_logger().info(f"Loaded {len(self._tasks)} object profile(s); dry_run={self._dry_run}")
        self.create_timer(1.0, self._start_once)

    def _load(self, path: Path) -> list[ObjectTask]:
        if not path.is_file():
            raise FileNotFoundError(f"objects_file not found: {path}")
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        indexed = {item["id"]: item for item in data.get("objects", [])}
        required = ("id", "model_name", "pick_pose", "place_pose", "grasp_width", "approach_distance", "lift_distance")
        tasks: list[ObjectTask] = []
        for object_id in data.get("execution_order", indexed.keys()):
            item = indexed.get(object_id)
            if item is None or any(key not in item for key in required):
                raise ValueError(f"invalid object profile: {object_id}")
            tasks.append(ObjectTask(
                object_id=item["id"], model_name=item["model_name"],
                pick_pose=item["pick_pose"], place_pose=item["place_pose"],
                grasp_width=float(item["grasp_width"]),
                approach_distance=float(item["approach_distance"]),
                lift_distance=float(item["lift_distance"]),
            ))
        return tasks

    def _start_once(self) -> None:
        if self._started:
            return
        self._started = True
        failed = [task.object_id for task in self._tasks if not self._run_task(task)]
        self.get_logger().info(f"Demo completed. Success={len(self._tasks) - len(failed)} Failed={len(failed)} failed_objects={failed}")
        self.completed = True

    def _run_task(self, task: ObjectTask) -> bool:
        for attempt in range(1, self._max_attempts + 1):
            self.get_logger().info(f"Processing {task.object_id} ({attempt}/{self._max_attempts})")
            try:
                for stage in STAGES:
                    self._run_stage(task, stage)
                self.get_logger().info(f"{task.object_id} completed")
                return True
            except TimeoutError as error:
                self.get_logger().warning(f"{task.object_id}: {error}; recovery=RETURN_SAFE")
        self.get_logger().error(f"{task.object_id} failed after retries")
        return False

    def _run_stage(self, task: ObjectTask, stage: str) -> None:
        started = monotonic()
        if not self._dry_run:
            raise TimeoutError("live adapter is intentionally disabled until robot integration is configured")
        self.get_logger().info(f"[{task.object_id}] {stage} (dry-run)")
        sleep(0.02)
        if monotonic() - started > self._stage_timeout:
            raise TimeoutError(f"{stage} timeout")


def main() -> None:
    rclpy.init()
    node = TaskManager()
    try:
        while rclpy.ok() and not node.completed:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
