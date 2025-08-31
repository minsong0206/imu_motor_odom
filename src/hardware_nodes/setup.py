from setuptools import setup, find_packages

package_name = 'hardware_nodes'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(include=[package_name]),
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='you',
    maintainer_email='you@example.com',
    description='IMU publisher and Motor driver nodes',
    license='MIT',
    entry_points={
        'console_scripts': [
            'imu_publisher = hardware_nodes.imu_publisher:main',
            'motor_driver = hardware_nodes.motor_driver:main',
        ],
    },
)
