# Kế hoạch dự án Robot Arm gắp và di chuyển 5 vật thể

## 1. Tổng quan dự án

### 1.1. Tên dự án

```text
five_object_pick_and_place
```

### 1.2. Mục tiêu

Xây dựng một hệ thống mô phỏng robot arm bằng ROS 2 và Gazebo, có khả năng:

1. Khởi động tại tư thế an toàn.
2. Nhận danh sách 5 vật thể.
3. Lần lượt di chuyển đến từng vật thể.
4. Mở gripper và tiếp cận vật thể.
5. Gắp vật thể.
6. Nâng vật thể lên khỏi bàn.
7. Di chuyển vật thể đến vị trí đích.
8. Thả vật thể.
9. Quay về tư thế an toàn.
10. Tiếp tục cho đến khi hoàn thành đủ 5 vật thể.

### 1.3. Kết quả demo mong muốn

```text
Khu vực lấy vật                     Khu vực đặt vật

[Cube nhỏ]                          [Vị trí 1]
[Cuboid dài]                        [Vị trí 2]
[Cylinder đứng]  -> Robot arm ->    [Vị trí 3]
[Cylinder nằm]                      [Vị trí 4]
[Sphere]                            [Vị trí 5]
```

---

## 2. Phạm vi dự án

### 2.1. Phiên bản đầu tiên

Phiên bản MVP bao gồm:

- Một robot arm.
- Một gripper hai ngón.
- Một bàn thao tác.
- Năm vật thể có hình dạng khác nhau.
- Năm vị trí đặt vật cố định.
- Tọa độ vật thể được khai báo trước.
- Robot tự động thực hiện toàn bộ chuỗi gắp và đặt.
- Có kiểm tra va chạm.
- Có cơ chế thử lại khi lập kế hoạch thất bại.
- Có log kết quả của từng vật thể.
- Có thể reset và chạy lại demo.

### 2.2. Chưa thực hiện ngay

Các chức năng sau sẽ được để dành cho giai đoạn mở rộng:

- Camera RGB-D.
- AI nhận diện vật thể.
- YOLO.
- Point cloud.
- Grasp pose estimation bằng machine learning.
- Điều khiển lực.
- Vật thể xuất hiện ở vị trí ngẫu nhiên.
- Kết nối robot thật.
- Điều khiển hoàn toàn dựa trên ma sát vật lý.

---

## 3. Công nghệ sử dụng

### 3.1. Nền tảng chính

- Ubuntu 24.04.
- ROS 2 Jazzy.
- Gazebo Harmonic.
- MoveIt 2.
- MoveIt Task Constructor.
- ros2_control.
- gz_ros2_control.
- RViz2.
- TF2.
- C++.
- Python.
- YAML.

### 3.2. Robot được đề xuất

Sử dụng:

```text
Franka FR3 + Franka Hand
```

Lý do lựa chọn:

- Có sẵn mô hình robot.
- Có gripper hai ngón.
- Có cấu hình MoveIt.
- Có thể sử dụng trong Gazebo.
- Có sẵn planning group.
- Có sẵn kinematics solver.
- Không cần tự xây dựng inverse kinematics từ đầu.
- Phù hợp cho dự án học ROS 2 manipulation.

### 3.3. Ngôn ngữ lập trình

Khuyến nghị:

- C++ cho MoveIt Task Constructor và motion planning.
- Python cho các script hỗ trợ, kiểm thử hoặc quản lý cấu hình.
- YAML cho thông số robot, vật thể và vị trí.

---

## 4. Kiến trúc hệ thống

```text
                          +----------------------+
                          |     task_manager     |
                          | State machine 5 vật  |
                          +----------+-----------+
                                     |
                                     v
                    +--------------------------------+
                    | MoveIt Task Constructor         |
                    | - Move to pre-grasp             |
                    | - Approach                      |
                    | - Grasp                         |
                    | - Lift                          |
                    | - Transfer                      |
                    | - Place                         |
                    | - Retreat                       |
                    +---------------+----------------+
                                    |
                                    v
                         +-----------------------+
                         | move_group / MoveIt   |
                         | IK + Motion Planning  |
                         +-----------+-----------+
                                     |
                                     v
                    +--------------------------------+
                    | joint_trajectory_controller    |
                    | gripper_controller             |
                    +---------------+----------------+
                                    |
                                    v
                         +-----------------------+
                         |   gz_ros2_control     |
                         +-----------+-----------+
                                     |
                                     v
                         +-----------------------+
                         |   Gazebo Harmonic     |
                         | Robot + bàn + 5 vật   |
                         +-----------------------+
```

---

## 5. Các node chính

## 5.1. task_manager

Node điều phối toàn bộ demo.

Nhiệm vụ:

- Đọc danh sách vật thể từ file YAML.
- Đọc thứ tự thực hiện.
- Chọn vật thể tiếp theo.
- Gọi pipeline pick-and-place.
- Theo dõi trạng thái thực thi.
- Thử lại khi thất bại.
- Chuyển sang vật thể tiếp theo.
- Tổng hợp kết quả cuối cùng.

State machine đề xuất:

```text
IDLE
  |
  v
SELECT_OBJECT
  |
  v
MOVE_TO_PRE_GRASP
  |
  v
OPEN_GRIPPER
  |
  v
APPROACH_OBJECT
  |
  v
CLOSE_GRIPPER
  |
  v
ATTACH_OBJECT
  |
  v
LIFT_OBJECT
  |
  v
MOVE_TO_PLACE
  |
  v
LOWER_OBJECT
  |
  v
OPEN_GRIPPER
  |
  v
DETACH_OBJECT
  |
  v
RETREAT
  |
  v
NEXT_OBJECT
```

---

## 5.2. pick_place_executor

Node hoặc class chứa pipeline MoveIt Task Constructor.

Đầu vào:

```text
object_id
object_pose
place_pose
grasp_width
approach_direction
lift_distance
grasp_orientation
```

Đầu ra:

```text
success
error_code
failed_stage
planning_time
execution_time
```

Nhiệm vụ:

- Tạo task.
- Thêm các stage.
- Lập kế hoạch.
- Chọn solution phù hợp.
- Thực thi trajectory.
- Trả kết quả cho task manager.

---

## 5.3. grasp_manager

Quản lý việc gắp và thả vật thể trong Gazebo.

Nhiệm vụ:

- Kiểm tra khoảng cách giữa gripper và vật thể.
- Gửi lệnh attach vật thể.
- Gửi lệnh detach vật thể.
- Theo dõi trạng thái joint tạm thời.
- Báo lỗi nếu attach không thành công.

---

## 5.4. scene_manager

Quản lý MoveIt Planning Scene.

Nhiệm vụ:

- Thêm bàn vào Planning Scene.
- Thêm năm collision object.
- Cập nhật pose vật thể.
- Chuyển vật thể sang attached collision object khi được gắp.
- Đưa vật thể trở lại world khi được thả.
- Đồng bộ trạng thái với Gazebo.

---

## 6. Cơ chế gắp vật thể

### 6.1. Attach trong MoveIt

Khi vật thể được gắp, MoveIt cần biết vật thể đang nằm trong gripper.

Mục đích:

- Không coi vật thể đang cầm là chướng ngại vật đối với ngón tay.
- Tính va chạm giữa vật thể đang cầm với bàn.
- Lập kế hoạch dựa trên kích thước vật thể.
- Hiển thị vật thể di chuyển cùng robot trong RViz.

### 6.2. Attach trong Gazebo

MoveIt không làm vật thể vật lý tự dính vào gripper trong Gazebo.

Vì vậy cần một cơ chế attach riêng trong simulator.

Phương án MVP:

```text
Logical grasp bằng DetachableJoint
```

Quy trình:

1. Gripper đến gần vật thể.
2. Kiểm tra khoảng cách.
3. Đóng gripper.
4. Tạo fixed joint tạm thời.
5. Vật thể di chuyển cùng gripper.
6. Khi thả, xóa fixed joint.

Ưu điểm:

- Ổn định.
- Dễ demo.
- Ít phụ thuộc vào friction.
- Không cần tuning vật lý phức tạp.
- Phù hợp cho dự án đầu tiên.

### 6.3. Physics grasp

Giai đoạn nâng cao có thể bỏ logical attach và sử dụng:

- Contact.
- Friction.
- Mass.
- Inertia.
- Gripper force.
- Controller tuning.

Tuy nhiên phương án này khó ổn định hơn và không nên làm ngay từ đầu.

---

## 7. Thiết kế 5 vật thể

| ID | Vật thể | Điểm khác biệt | Kiểu gắp |
|---|---|---|---|
| object_1 | Cube nhỏ | Kích thước nhỏ | Gắp từ trên |
| object_2 | Cuboid dài | Chiều dài lớn | Gắp theo cạnh ngắn |
| object_3 | Cylinder đứng | Mặt cong | Gắp hai bên |
| object_4 | Cylinder nằm | Hướng khác | Xoay cổ tay |
| object_5 | Sphere | Khó giữ bằng ma sát | Logical attach |

Mỗi vật thể cần có:

- Tên model riêng.
- Màu sắc riêng.
- Visual geometry.
- Collision geometry.
- Mass.
- Inertia.
- Pose ban đầu.
- Pose đích.
- Grasp width.
- Pre-grasp offset.
- Lift distance.
- Grasp orientation.

Ví dụ file cấu hình:

```yaml
objects:
  - id: object_1
    model_name: red_cube
    shape: box
    grasp_width: 0.035
    approach_distance: 0.10
    lift_distance: 0.15
    pick_pose:
      position: [0.45, -0.25, 0.76]
      orientation: [0.0, 1.0, 0.0, 0.0]
    place_pose:
      position: [0.45, 0.25, 0.76]
      orientation: [0.0, 1.0, 0.0, 0.0]

  - id: object_2
    model_name: blue_cylinder
    shape: cylinder
    grasp_width: 0.045
    approach_distance: 0.12
    lift_distance: 0.15
    pick_pose:
      position: [0.55, -0.20, 0.76]
      orientation: [0.0, 1.0, 0.0, 0.0]
    place_pose:
      position: [0.55, 0.25, 0.76]
      orientation: [0.0, 1.0, 0.0, 0.0]
```

Không nên hard-code tọa độ trong mã nguồn.

---

## 8. Cấu trúc workspace đề xuất

```text
~/arm_ws/
├── src/
│   ├── five_object_bringup/
│   │   ├── launch/
│   │   │   ├── simulation.launch.py
│   │   │   ├── moveit.launch.py
│   │   │   └── demo.launch.py
│   │   └── config/
│   │       └── demo_params.yaml
│   │
│   ├── five_object_gazebo/
│   │   ├── worlds/
│   │   │   └── pick_place_world.sdf
│   │   ├── models/
│   │   │   ├── red_cube/
│   │   │   ├── long_cuboid/
│   │   │   ├── standing_cylinder/
│   │   │   ├── horizontal_cylinder/
│   │   │   └── sphere/
│   │   └── config/
│   │       └── bridge.yaml
│   │
│   ├── five_object_task/
│   │   ├── src/
│   │   │   ├── task_manager.cpp
│   │   │   ├── pick_place_executor.cpp
│   │   │   └── scene_manager.cpp
│   │   ├── include/
│   │   └── config/
│   │       ├── objects.yaml
│   │       └── grasp_profiles.yaml
│   │
│   ├── five_object_grasp/
│   │   ├── src/
│   │   │   └── grasp_manager.cpp
│   │   └── config/
│   │       └── attachment_topics.yaml
│   │
│   └── five_object_interfaces/
│       ├── action/
│       │   └── PickAndPlace.action
│       ├── msg/
│       │   └── ObjectTask.msg
│       └── srv/
│           └── ResetDemo.srv
```

Ở giai đoạn đầu chỉ cần tạo:

```text
five_object_bringup
five_object_gazebo
five_object_task
```

---

# 9. Kế hoạch triển khai chi tiết

## Giai đoạn 1: Kiểm tra môi trường

### Mục tiêu

Xác nhận môi trường ROS 2 hoạt động trước khi xây dựng dự án.

### Công việc

- Kiểm tra ROS 2 Jazzy.
- Kiểm tra Gazebo Harmonic.
- Kiểm tra RViz2.
- Kiểm tra MoveIt 2.
- Kiểm tra ros2_control.
- Kiểm tra gz_ros2_control.
- Kiểm tra colcon workspace.

### Tiêu chí hoàn thành

- Gazebo mở được world rỗng.
- RViz2 chạy không lỗi.
- MoveIt demo chạy được.
- Controller demo hoạt động.
- Không có lỗi thiếu package quan trọng.

---

## Giai đoạn 2: Chạy robot trong RViz bằng fake hardware

### Mục tiêu

Kiểm tra robot model và MoveIt mà chưa cần Gazebo.

### Công việc

- Load Franka FR3.
- Load Franka Hand.
- Kiểm tra robot_description.
- Kiểm tra robot_description_semantic.
- Kiểm tra TF.
- Kiểm tra planning group.
- Kiểm tra end-effector.
- Lập kế hoạch bằng interactive marker.
- Thực hiện Plan và Execute bằng fake hardware.

### Pose cần tạo

```text
home
ready
pre_grasp
safe
```

### Tiêu chí hoàn thành

- Robot hiển thị đầy đủ trong RViz.
- Không thiếu TF.
- IK hoạt động.
- Robot chuyển được giữa home và ready.
- Gripper hiển thị đúng.
- Không có lỗi planning group.

---

## Giai đoạn 3: Chạy robot trong Gazebo

### Mục tiêu

Kết nối robot với Gazebo thông qua gz_ros2_control.

### Công việc

- Spawn robot.
- Khởi động robot_state_publisher.
- Khởi động joint_state_broadcaster.
- Khởi động arm trajectory controller.
- Khởi động gripper controller.
- Kiểm tra joint states.
- Gửi trajectory thử nghiệm.
- Điều khiển mở và đóng gripper.

### Tiêu chí hoàn thành

- Robot xuất hiện đúng vị trí.
- /joint_states có dữ liệu.
- Arm controller active.
- Gripper controller active.
- Robot thực thi trajectory từ MoveIt.
- Robot không bị sập do trọng lực.
- RViz và Gazebo đồng bộ.

---

## Giai đoạn 4: Xây dựng world

### Thành phần world

- Ground plane.
- Bàn thao tác.
- Robot.
- Năm vật thể.
- Năm vị trí đích.
- Marker hoặc khay đặt vật.
- Ánh sáng.
- Camera quan sát mặc định của Gazebo.

### Công việc

- Tạo file SDF world.
- Tạo model cho từng vật thể.
- Khai báo collision.
- Khai báo inertial.
- Khai báo mass.
- Đặt robot cạnh bàn.
- Đặt vật thể trong workspace của robot.

### Tiêu chí hoàn thành

- Vật thể không xuyên bàn.
- Vật thể không bay khi bắt đầu mô phỏng.
- Robot tiếp cận được toàn bộ vật thể.
- Các vị trí đích đủ xa nhau.
- World reset ổn định.

---

## Giai đoạn 5: Xây dựng Planning Scene

### Mục tiêu

Đồng bộ môi trường Gazebo với MoveIt.

### Công việc

- Thêm mặt bàn vào Planning Scene.
- Thêm năm collision object.
- Khai báo frame_id chính xác.
- Đồng bộ pose vật thể.
- Hiển thị collision object trong RViz.
- Kiểm tra allowed collision matrix.

### Tiêu chí hoàn thành

- RViz hiển thị đủ năm vật thể.
- MoveIt không lập kế hoạch xuyên bàn.
- Robot tránh vật thể chưa được gắp.
- Pose vật thể trong RViz khớp Gazebo.

---

## Giai đoạn 6: Gắp một vật thể

### Mục tiêu

Hoàn thành toàn bộ pipeline với object_1.

### Trình tự

```text
1. Move home
2. Open gripper
3. Move to pre-grasp
4. Approach
5. Close gripper
6. Attach trong Gazebo
7. Attach trong MoveIt
8. Lift
9. Move to pre-place
10. Lower
11. Open gripper
12. Detach trong Gazebo
13. Detach trong MoveIt
14. Retreat
15. Return home
```

### MoveIt Task Constructor stages

Có thể sử dụng:

- CurrentState.
- MoveTo.
- MoveRelative.
- GenerateGraspPose.
- ComputeIK.
- ModifyPlanningScene.
- Connect.
- SerialContainer.

### Tiêu chí hoàn thành

- Gắp được một vật thể.
- Vật thể di chuyển cùng robot.
- Vật thể được đặt đúng vị trí.
- Không va chạm với bàn.
- Planning Scene không bị lệch trạng thái.
- Chạy lặp lại ít nhất năm lần ổn định.

---

## Giai đoạn 7: Mở rộng lên năm vật thể

### Cấu hình thứ tự

```yaml
execution_order:
  - object_1
  - object_2
  - object_3
  - object_4
  - object_5
```

### Logic thực hiện

```cpp
for (const auto &object : objects)
{
    select_object(object);
    create_pick_place_task(object);
    plan();
    execute();
    verify_result();
}
```

### Mỗi vật thể cần profile riêng

- Gripper width.
- TCP orientation.
- Pre-grasp distance.
- Approach direction.
- Lift distance.
- Place orientation.
- Allowed collision links.

### Tiêu chí hoàn thành

- Hoàn thành đủ năm vật thể trong một lần chạy.
- Không cần thao tác thủ công trong RViz.
- Một vật thất bại không làm node crash.
- Có log kết quả cho từng vật thể.
- Có tổng kết số vật thành công và thất bại.

---

## Giai đoạn 8: Xử lý lỗi và recovery

### Các lỗi cần xử lý

- Không tìm được IK.
- Không tìm được trajectory.
- Controller từ chối trajectory.
- Gripper không đến đúng vị trí.
- Attach thất bại.
- Detach thất bại.
- Vật thể bị rơi.
- Vật thể đã bị dịch khỏi vị trí dự kiến.
- Planning Scene không đồng bộ.
- Timeout khi thực thi.

### Chiến lược recovery

```text
Thất bại lần 1
    |
    v
Lập kế hoạch lại
    |
    v
Thử orientation khác
    |
    v
Quay về safe pose
    |
    v
Đánh dấu object failed
    |
    v
Chuyển sang object tiếp theo
```

### Cấu hình đề xuất

```yaml
max_planning_attempts: 3
planning_timeout: 5.0
execution_timeout: 15.0
attach_distance_threshold: 0.03
retry_delay: 1.0
```

---

## Giai đoạn 9: Tạo launch file hoàn chỉnh

### Lệnh chạy cuối cùng

```bash
ros2 launch five_object_bringup demo.launch.py
```

### demo.launch.py cần khởi động

- Gazebo.
- Robot description.
- robot_state_publisher.
- ros2_control.
- Controllers.
- MoveIt.
- RViz.
- Scene manager.
- Grasp manager.
- Task manager.

### Interface điều khiển

Có thể tạo action:

```bash
ros2 action send_goal /run_pick_place_demo   five_object_interfaces/action/PickAndPlace "{}"
```

Các service hỗ trợ:

```text
/start_demo
/stop_demo
/reset_demo
/skip_current_object
```

---

## Giai đoạn 10: Kiểm thử và tối ưu

### Kiểm thử chức năng

- Gắp đúng vật thể.
- Đặt đúng vị trí.
- Gripper mở và đóng đúng thời điểm.
- Không va chạm.
- Reset được world.
- Chạy lại được demo.
- Không còn object bị attach sau khi reset.

### Kiểm thử độ ổn định

Mục tiêu:

```text
10 lần chạy toàn bộ demo
Ít nhất 9 lần hoàn thành đủ 5 vật thể
Không có node crash
Không có vật thể xuyên bàn
Không có controller inactive
```

### Kiểm thử hiệu năng

Theo dõi:

- CPU.
- RAM.
- Real-time factor của Gazebo.
- Planning time.
- Execution time.
- Tần suất lỗi IK.
- Tần suất lỗi attach.

---

# 10. Action, message và service đề xuất

## 10.1. PickAndPlace.action

```text
string object_id
geometry_msgs/PoseStamped pick_pose
geometry_msgs/PoseStamped place_pose
---
bool success
int32 error_code
string message
---
string current_stage
float32 progress
```

## 10.2. ObjectTask.msg

```text
string object_id
string model_name
geometry_msgs/PoseStamped pick_pose
geometry_msgs/PoseStamped place_pose
float64 grasp_width
float64 lift_distance
```

## 10.3. ResetDemo.srv

```text
bool reset_world
---
bool success
string message
```

---

# 11. Logging đề xuất

Ví dụ log:

```text
[INFO] [task_manager]: Bắt đầu demo với 5 vật thể
[INFO] [task_manager]: Đang xử lý object_1
[INFO] [pick_place_executor]: Stage pre-grasp thành công
[INFO] [grasp_manager]: Attach object_1 thành công
[INFO] [pick_place_executor]: Đặt object_1 thành công
[INFO] [task_manager]: object_1 completed
```

Khi lỗi:

```text
[WARN] [pick_place_executor]: Không tìm được IK cho object_3
[WARN] [task_manager]: Thử lại object_3, lần 2/3
[ERROR] [task_manager]: object_3 thất bại sau 3 lần
```

Tổng kết:

```text
Demo completed
Success: 4
Failed: 1
Failed objects: object_3
Total time: 82.4 seconds
```

---

# 12. Tiêu chí hoàn thành dự án

## 12.1. Chức năng

- Robot xử lý đủ năm vật thể.
- Mỗi vật thể có profile gắp riêng.
- Vật thể được đặt đúng vị trí.
- Có kiểm tra va chạm.
- Có attach và detach.
- Có recovery.
- Có thể reset và chạy lại.

## 12.2. Chất lượng mã nguồn

- Không hard-code toàn bộ tọa độ.
- Thông số được lưu trong YAML.
- Node có trách nhiệm rõ ràng.
- Có timeout.
- Có retry.
- Có log theo stage.
- Có action cho tác vụ dài.
- Có README.
- Có launch file duy nhất để chạy demo.

## 12.3. Tài liệu

Dự án hoàn chỉnh nên có:

- README.md.
- Architecture diagram.
- Hướng dẫn cài đặt.
- Hướng dẫn chạy.
- Danh sách dependency.
- Video demo.
- Ảnh RViz.
- Ảnh Gazebo.
- Mô tả lỗi thường gặp.
- Roadmap mở rộng.

---

# 13. Giai đoạn mở rộng

## 13.1. Thêm camera

Pipeline:

```text
Gazebo camera
    |
    v
ros_gz_image
    |
    v
OpenCV hoặc AprilTag
    |
    v
Pose vật thể trong camera frame
    |
    v
TF2 transform sang base frame
    |
    v
MoveIt Task Constructor
```

Thứ tự nâng cấp:

1. Nhận diện màu bằng OpenCV.
2. Dùng AprilTag.
3. Random vị trí vật thể.
4. Nhận diện hình dạng.
5. Depth camera.
6. Point cloud.
7. Grasp pose estimation.

## 13.2. Physics grasp

- Bỏ logical joint.
- Điều khiển lực gripper.
- Tuning friction.
- Tuning mass và inertia.
- Kiểm tra contact.
- Phát hiện vật bị rơi.

## 13.3. Robot thật

- Thay fake hardware bằng hardware interface.
- Thêm giới hạn vận tốc.
- Thêm emergency stop.
- Thêm workspace safety.
- Hiệu chuẩn camera.
- Hiệu chuẩn TCP.
- Thêm collision monitoring.

---

# 14. Thứ tự thực hiện tối ưu

```text
1. Kiểm tra ROS 2, Gazebo và MoveIt
2. Chạy FR3 trong RViz bằng fake hardware
3. Điều khiển gripper trong RViz
4. Chạy FR3 trong Gazebo
5. Điều khiển arm bằng controller
6. Điều khiển gripper trong Gazebo
7. Tạo bàn và một vật thể
8. Đồng bộ Planning Scene
9. Gắp và đặt một vật thể
10. Ổn định attach và detach
11. Mở rộng lên năm vật thể
12. Thêm retry và recovery
13. Tạo launch file hoàn chỉnh
14. Kiểm thử 10 lần
15. Tối ưu CPU và simulation
16. Thêm camera nếu cần
```

Không nên triển khai camera hoặc AI trước khi pipeline một vật thể hoạt động ổn định.

---

# 15. Lưu ý về hiệu năng

Do Gazebo có thể làm laptop nóng, nên áp dụng:

- Dùng fake hardware trong các giai đoạn đầu.
- Chỉ bật Gazebo khi cần kiểm tra physics.
- Tắt camera khi chưa cần perception.
- Giảm chất lượng render.
- Giảm số lượng sensor.
- Dùng collision geometry đơn giản.
- Hạn chế mesh có số polygon cao.
- Theo dõi real-time factor.
- Tắt RViz khi chỉ kiểm tra Gazebo.
- Tắt Gazebo GUI khi chạy automated test.

---

# 16. Kỹ năng đạt được sau dự án

Dự án này giúp thực hành:

- ROS 2 package.
- ROS 2 launch.
- Publisher và subscriber.
- Action và service.
- TF2.
- URDF/Xacro.
- SDF.
- Gazebo Harmonic.
- ros2_control.
- gz_ros2_control.
- MoveIt 2.
- MoveIt Task Constructor.
- Motion planning.
- Inverse kinematics.
- Collision checking.
- Gripper control.
- Planning Scene.
- State machine.
- Error recovery.
- YAML configuration.
- Logging.
- Automated testing.
- Computer vision ở giai đoạn mở rộng.

---

# 17. Milestone tổng thể

| Milestone | Kết quả |
|---|---|
| M1 | Môi trường ROS 2, Gazebo, MoveIt hoạt động |
| M2 | FR3 lập kế hoạch được trong RViz |
| M3 | FR3 thực thi trajectory trong Gazebo |
| M4 | Gripper mở và đóng được |
| M5 | World có bàn và năm vật thể |
| M6 | Planning Scene đồng bộ |
| M7 | Gắp được một vật thể |
| M8 | Đặt được một vật thể |
| M9 | Hoàn thành năm vật thể |
| M10 | Có retry, recovery và logging |
| M11 | Có launch file chạy toàn bộ demo |
| M12 | Chạy ổn định ít nhất 9/10 lần |

---

# 18. Bước thực hiện đầu tiên

Bước đầu tiên của dự án là:

```text
Thiết lập Franka FR3 với Franka Hand trong RViz bằng fake hardware,
sau đó kiểm tra Plan và Execute bằng MoveIt 2.
```

Chỉ chuyển sang Gazebo sau khi:

- Robot model hiển thị đúng.
- TF đầy đủ.
- IK hoạt động.
- Gripper được nhận đúng.
- Robot chuyển được giữa home và ready.
