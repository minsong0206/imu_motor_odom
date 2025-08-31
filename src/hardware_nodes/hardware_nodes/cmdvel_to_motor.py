#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import hardware_nodes.motor_driver as md

MAX_SPEED_MPS = 0.6
DEADBAND = 0.02
STOP_TIMEOUT = 0.5

class CmdVelToMotor(Node):
    def __init__(self):
        super().__init__('cmdvel_to_motor')
        self.sub = self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
        self.last_cmd_time = self.get_clock().now()
        self.handle = md.setup()
        self.timer = self.create_timer(0.05, self.on_timer)
        self.get_logger().info('cmdvel_to_motor started')

    def on_cmd(self, msg: Twist):
        v = float(msg.linear.x)
        self.last_cmd_time = self.get_clock().now()

        if abs(v) < DEADBAND:
            md.stop(self.handle)
            return

        duty = int(min(100, max(0, (abs(v)/MAX_SPEED_MPS)*100)))
        if v > 0: md.forward(self.handle, duty)
        else:     md.backward(self.handle, duty)

    def on_timer(self):
        if (self.get_clock().now() - self.last_cmd_time).nanoseconds * 1e-9 > STOP_TIMEOUT:
            md.stop(self.handle)

def main():
    rclpy.init()
    node = CmdVelToMotor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
