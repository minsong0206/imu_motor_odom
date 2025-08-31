import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
import smbus   # I2C 통신
import math
import time

class ImuPublisher(Node):
    def __init__(self):
        super().__init__('imu_publisher')
        self.publisher_ = self.create_publisher(Imu, '/imu/data', 10)
        timer_period = 0.02  # 50 Hz
        self.timer = self.create_timer(timer_period, self.timer_callback)

        # I2C 초기화 (MPU6050 기준 주소: 0x68)
        self.bus = smbus.SMBus(1)
        self.address = 0x68
        self.bus.write_byte_data(self.address, 0x6B, 0)  # Sleep 해제

        self.get_logger().info("IMU Publisher started (/imu/data)")

    def read_word_2c(self, reg):
        high = self.bus.read_byte_data(self.address, reg)
        low = self.bus.read_byte_data(self.address, reg+1)
        val = (high << 8) + low
        if val >= 0x8000:
            return -((65535 - val) + 1)
        else:
            return val

    def timer_callback(self):
        imu_msg = Imu()
        imu_msg.header.stamp = self.get_clock().now().to_msg()
        imu_msg.header.frame_id = 'imu_link'

        # 자이로 값 읽기 (deg/s → rad/s 변환)
        gyro_x = self.read_word_2c(0x43) / 131.0
        gyro_y = self.read_word_2c(0x45) / 131.0
        gyro_z = self.read_word_2c(0x47) / 131.0
        imu_msg.angular_velocity.x = math.radians(gyro_x)
        imu_msg.angular_velocity.y = math.radians(gyro_y)
        imu_msg.angular_velocity.z = math.radians(gyro_z)

        # 가속도 값 읽기 (단순 정규화)
        accel_x = self.read_word_2c(0x3B) / 16384.0
        accel_y = self.read_word_2c(0x3D) / 16384.0
        accel_z = self.read_word_2c(0x3F) / 16384.0
        imu_msg.linear_acceleration.x = accel_x * 9.81
        imu_msg.linear_acceleration.y = accel_y * 9.81
        imu_msg.linear_acceleration.z = accel_z * 9.81

        # orientation (쿼터니언)은 여기선 생략 (EKF가 yaw 보정)
        imu_msg.orientation.w = 1.0

        self.publisher_.publish(imu_msg)

def main(args=None):
    rclpy.init(args=args)
    node = ImuPublisher()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
