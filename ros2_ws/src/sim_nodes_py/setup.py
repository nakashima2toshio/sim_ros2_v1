from setuptools import find_packages, setup

package_name = 'sim_nodes_py'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Your Name',
    maintainer_email='you@example.com',
    description='自作ノードの練習用パッケージ（P05 から使う）',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'hello_node = sim_nodes_py.hello_node:main',
            'circle_driver = sim_nodes_py.circle_driver:main',
            'pose_logger = sim_nodes_py.pose_logger:main',
            'qos_publisher = sim_nodes_py.qos_publisher:main',
            'qos_subscriber = sim_nodes_py.qos_subscriber:main',
            'spawn_client = sim_nodes_py.spawn_client:main',
            'distance_server = sim_nodes_py.distance_server:main',
        ],
    },
)
