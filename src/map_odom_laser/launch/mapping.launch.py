# mapping.launch.py
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    input_odom = LaunchConfiguration('input_odom_topic')
    scan_topic = LaunchConfiguration('scan_topic')

    return LaunchDescription([
        # 런치 인자
        DeclareLaunchArgument('input_odom_topic', default_value='/laser_imu/odom'),
        DeclareLaunchArgument('scan_topic', default_value='/scan'),

        # base_link → rplidar_link (정적 TF)  : x y z qx qy qz qw parent child
        Node(
            package='tf2_ros', executable='static_transform_publisher',
            name='static_tf_lidar',
            arguments=['0.12', '0.0', '0.20', '0', '0', '0', '1.0', 'base_link', 'rplidar_link']
        ),

        # IMU+LiDAR 오도메를 /odom + TF(odom→base_link)로 표준화
        Node(
            package='map_odom_laser', executable='odom_bridge', name='odom_bridge',
            parameters=[{
                'input_odom_topic': input_odom,
                'odom_frame': 'odom',
                'base_frame': 'base_link'
            }],
            output='screen'
        ),

        # slam_toolbox (외부 odom 사용)
        Node(
            package='slam_toolbox', executable='async_slam_toolbox_node', name='slam_toolbox',
            parameters=[{
                'base_frame': 'base_link',
                'odom_frame': 'odom',
                'map_frame': 'map',
                'scan_topic': scan_topic
            }],
            output='screen'
        ),
    ])
