# Five-object pick and place (FR3 MVP)

## Current implementation

This workspace provides a Gazebo Harmonic world with a table and five distinct objects, YAML object profiles using the `fr3_link0` frame, and a safe ROS 2 batch workflow coordinator. The coordinator defaults to `dry_run:=true`: it logs all pick-and-place stages and **does not** command a robot or attach objects.

The application source tree [`src/`](src) contains only the project packages. Franka source dependencies are isolated in [`franka_dependencies/`](franka_dependencies), while ROS 2 control and Gazebo control integration are supplied by installed ROS Jazzy APT packages. The validated fake-hardware configuration uses planning group `fr3_arm`, end effector `fr3_hand`, and controllers `fr3_arm_controller` / `fr3_gripper`.

## Dependency layout

- [`franka_dependencies/src/franka_ros2`](franka_dependencies/src/franka_ros2), [`franka_dependencies/src/franka_description`](franka_dependencies/src/franka_description), and [`franka_dependencies/src/libfranka`](franka_dependencies/src/libfranka) are source-built only because no matching Jazzy APT packages are available.
- `ros2_control`, controllers, and `gz_ros2_control` are installed from APT. The source clone is intentionally not retained in [`src/`](src).
- [`franka_dependencies/COLCON_IGNORE`](franka_dependencies/COLCON_IGNORE) prevents a normal project build from discovering and rebuilding the nested dependency workspace.

## Build

Build the dependency workspace once after cloning or changing Franka sources:

```bash
source /opt/ros/jazzy/setup.bash
cd franka_dependencies
colcon build --symlink-install --cmake-args -DBUILD_TESTING=OFF -DBUILD_TESTS=OFF
```

Build the project overlay from the repository root:

```bash
source /opt/ros/jazzy/setup.bash
source franka_dependencies/install/setup.bash
colcon build --base-paths src --symlink-install
source install/setup.bash
```

## Run FR3 + Franka Hand in MoveIt fake hardware

Every new terminal must source both overlays in this order:

```bash
source /opt/ros/jazzy/setup.bash
source franka_dependencies/install/setup.bash
source install/setup.bash
ros2 launch five_object_bringup fr3_fake_hardware.launch.py
```

This is safe for a development machine: it fixes `robot_ip:=dont-care` and `use_fake_hardware:=true`. Follow [`docs/fr3-fake-hardware-validation.md`](docs/fr3-fake-hardware-validation.md) to validate RViz, joint states, controllers, and named poses.

## Run FR3 + Franka Hand in the five-object Gazebo world

```bash
source /opt/ros/jazzy/setup.bash
source franka_dependencies/install/setup.bash
source install/setup.bash
ros2 launch five_object_bringup fr3_gazebo.launch.py rviz:=false
```

This launches the project world, spawns the official FR3 + Franka Hand model at the world origin, bridges simulation time, activates `joint_state_broadcaster` plus `joint_position_example_controller`, and starts `scene_manager`. Gazebo runs server-only (`-s`) so `gz_ros2_control` does not depend on the workstation OpenGL/EGL GUI stack; start a separate Gazebo GUI client only when interactive visualization is needed. The scene manager continuously publishes a PlanningScene diff containing `work_table` and the five Gazebo collision objects in MoveIt's `base` planning frame. The task manager remains `dry_run:=true`, so it only records the five-object workflow and does not command grasping, MoveIt execution, or Gazebo attachment.

The official position example controller performs a small joint-space demonstration motion. It is used only to validate Gazebo `ros2_control` interfaces; it is not the final MoveIt trajectory controller. To start Gazebo with the effort-based trajectory controller expected by the FR3 MoveIt configuration instead, run:

```bash
ros2 launch five_object_bringup fr3_gazebo_trajectory_controller.launch.py
```

This launch waits for the official position example controller, loads `fr3_arm_controller`, then atomically deactivates the example controller and activates the seven-joint effort `JointTrajectoryController`. It exposes `/fr3_arm_controller/follow_joint_trajectory` but deliberately sends no trajectory goal. The task manager is disabled by this launch, and no gripper command or Gazebo/MoveIt attachment is performed.

To inspect the active controllers in another sourced terminal, run:

```bash
ros2 control list_controllers -c /controller_manager
```

To start the validated Gazebo + MoveIt integration without any motion command, run:

```bash
ros2 launch five_object_bringup fr3_gazebo_move_group.launch.py
```

It starts the official FR3 `move_group` configuration alongside the active effort trajectory controller. `move_group` consumes the FR3 joint states and the six collision objects published on `/planning_scene`; its `/get_planning_scene` service can be used to inspect the synchronized internal scene. This is a planning-stack prerequisite only: the launch does not call the planning or execution APIs, and it does not start the task manager.

To verify the PlanningScene payload from another sourced terminal, run:

```bash
ros2 topic echo --once /planning_scene
```

### Safe Python plan-only validation for red_cube

After starting the Gazebo + MoveIt stack above, run this from a second sourced terminal:

```bash
export ROS_DOMAIN_ID=65
ros2 run five_object_task red_cube_plan_only --ros-args \
  -p objects_file:="/home/ddd/projects/pick_and_place_ws/src/five_object_task/config/objects.yaml" \
  -p planning_time_sec:=15.0 \
  -p action_timeout_sec:=45.0 \
  -p service_timeout_sec:=30.0
```

The Python node queries `/get_planning_scene`, verifies the six collision objects and current robot state, then requests one collision-checked pre-grasp plan for `red_cube` through `/move_action`. It sets `planning_options.plan_only:=true` and requires a non-empty planned trajectory. It never calls `/execute_trajectory`, `/fr3_arm_controller/follow_joint_trajectory`, a gripper action, or a Gazebo/MoveIt attach API.

For a repeatable headless validation, use an unused ROS domain ID when other ROS/Gazebo sessions may be running:

```bash
export ROS_DOMAIN_ID=47
ros2 launch five_object_bringup fr3_gazebo.launch.py run_task_manager:=false rviz:=false
```

## Run the safe workflow and world

```bash
source /opt/ros/jazzy/setup.bash
source franka_dependencies/install/setup.bash
source install/setup.bash
ros2 launch five_object_bringup demo.launch.py
```

Run only orchestration without Gazebo:

```bash
ros2 launch five_object_bringup demo.launch.py start_gazebo:=false
```

## Before simulation motion

1. Complete the fake-hardware validation documented in [`docs/fr3-fake-hardware-validation.md`](docs/fr3-fake-hardware-validation.md).
2. FR3 + Franka Hand Gazebo spawning and `ros2_control` feedback are validated through [`fr3_gazebo.launch.py`](src/five_object_bringup/launch/fr3_gazebo.launch.py).
3. The MoveIt-compatible arm-controller prerequisite is validated through [`fr3_gazebo_trajectory_controller.launch.py`](src/five_object_bringup/launch/fr3_gazebo_trajectory_controller.launch.py); exposing its action endpoint alone does not authorize motion.
4. The Gazebo/MoveIt planning-scene integration is validated through [`fr3_gazebo_move_group.launch.py`](src/five_object_bringup/launch/fr3_gazebo_move_group.launch.py); it does not call plan or execution APIs.
5. [`red_cube_plan_only.py`](src/five_object_task/five_object_task/red_cube_plan_only.py) validates one collision-checked plan without execution; it is not a pick, gripper, or attachment test.
6. Implement the guarded live adapter in [`task_manager.py`](src/five_object_task/five_object_task/task_manager.py) with MoveIt planning/execution, PlanningScene attach/detach, and a verified Gazebo attachment plugin.
7. Validate a single cube five times in simulation before setting `dry_run:=false`.
