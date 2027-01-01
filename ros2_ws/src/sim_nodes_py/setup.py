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
            'move_to_server = sim_nodes_py.move_to_server:main',
            'move_to_client = sim_nodes_py.move_to_client:main',
            'deadlock_demo = sim_nodes_py.deadlock_demo:main',
            'deadlock_fixed = sim_nodes_py.deadlock_fixed:main',
            'turtle_tf_broadcaster = sim_nodes_py.turtle_tf_broadcaster:main',
            'turtle_follower = sim_nodes_py.turtle_follower:main',
            'static_frame = sim_nodes_py.static_frame:main',
            'managed_publisher = sim_nodes_py.managed_publisher:main',
            'clock_check = sim_nodes_py.clock_check:main',
            'obstacle_avoider = sim_nodes_py.obstacle_avoider:main',
            'color_tracker = sim_nodes_py.color_tracker:main',
            'patrol = sim_nodes_py.patrol:main',
            'patrol_wp = sim_nodes_py.patrol_wp:main',
            'bag_recorder = sim_nodes_py.bag_recorder:main',
        ],
    },
)
