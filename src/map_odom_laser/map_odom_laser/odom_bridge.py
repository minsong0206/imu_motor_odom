#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import TransformStamped
from tf2_ros import TransformBroadcaster

class OdomBridge(Node):
    def __init__(self):
        super().__init__('odom_bridge')
        self.input_topic = self.declare_parameter('input_odom_topic', '/laser_imu/odom') \
                               .get_parameter_value().string_value
        self.odom_frame  = self.declare_parameter('odom_frame', 'odom') \
                               .get_parameter_value().string_value
        self.base_frame  = self.declare_parameter('base_frame', 'base_link') \
                               .get_parameter_value().string_value

        self.pub = self.create_publisher(Odometry, 'odom', 10)
        self.tfb = TransformBroadcaster(self)
        self.sub = self.create_subscription(Odometry, self.input_topic, self.on_odom, 10)

        self.get_logger().info(
            f'odom_bridge: {self.input_topic} → /odom + TF({self.odom_frame}->{self.base_frame})'
        )

    def on_odom(self, msg: Odometry):
        # 프레임명 표준화
        msg.header.frame_id = self.odom_frame
        msg.child_frame_id  = self.base_frame
        self.pub.publish(msg)

        # TF(odom→base_link) 브로드캐스트
        t = TransformStamped()
        t.header.stamp = msg.header.stamp
        t.header.frame_id = self.odom_frame
        t.child_frame_id  = self.base_frame
        t.transform.translation.x = msg.pose.pose.position.x
        t.transform.translation.y = msg.pose.pose.position.y
        t.transform.translation.z = msg.pose.pose.position.z
        t.transform.rotation = msg.pose.pose.orientation
        self.tfb.sendTransform(t)

def main():
    rclpy.init()
    node = OdomBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
