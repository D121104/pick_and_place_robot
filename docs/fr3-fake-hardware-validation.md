# Xác thực FR3 + Franka Hand bằng fake hardware

Launch tái lập của workspace là [`fr3_fake_hardware.launch.py`](../src/five_object_bringup/launch/fr3_fake_hardware.launch.py). Launch này include cấu hình chính thức [`moveit.launch.py`](../franka_dependencies/src/franka_ros2/franka_fr3_moveit_config/launch/moveit.launch.py) với `robot_ip:=dont-care`, `use_fake_hardware:=true`, `load_gripper:=true`, và `ee_id:=franka_hand`; vì vậy không kết nối hay điều khiển robot vật lý.

## Khởi động

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
ros2 launch five_object_bringup fr3_fake_hardware.launch.py
```

## Điều kiện đạt

- RViz hiển thị model `fr3`, planning group `fr3_arm`, và end effector `fr3_hand`.
- `move_group` khởi động thành công và log có `You can start planning now`.
- Kiểm tra controller:

```bash
ros2 control list_controllers -c /controller_manager
```

  Cần có `fr3_arm_controller` ở trạng thái `active` và `joint_state_broadcaster` ở trạng thái `active`.
- Kiểm tra state của arm và hand:

```bash
ros2 topic echo --once /joint_states
ros2 topic echo --once /franka/joint_states
ros2 topic echo --once /fr3_gripper/joint_states
```

- Trong Motion Planning của RViz, lần lượt chọn trạng thái arm `ready`, `extended` và trạng thái hand `open`, `close`. Giá trị chuẩn được ghi trong [`fr3_named_poses.yaml`](../src/five_object_bringup/config/fr3_named_poses.yaml).
- Chỉ thử Plan trong RViz trước. Không chuyển `dry_run:=false` cho task manager ở giai đoạn fake hardware.

## Kết quả smoke test hiện tại

Smoke test đã xác nhận [`fr3_arm_controller`](../franka_dependencies/src/franka_ros2/franka_fr3_moveit_config/config/fr3_controllers.yaml) được configured/activated, các topic joint state của arm/gripper có mặt, và MoveIt sẵn sàng lập kế hoạch. Cảnh báo thiếu plugin octomap và action `/recognize_objects` là chức năng perception tùy chọn, chưa phải lỗi của fake hardware hay MoveIt planning cơ bản.

## Bước kế tiếp

Sau khi checklist trên đạt, đưa FR3 vào Gazebo qua `franka_gazebo_hardware`/`gz_ros2_control`, đặt lại pose table/vật thể theo `fr3_link0`, rồi đồng bộ Gazebo với MoveIt PlanningScene trước khi triển khai MTC pick-and-place.
