from setuptools import setup

package_name = "warehouse_robot"

setup(
    name=package_name,
    version="1.0.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", ["launch/warehouse_robot.launch.py"]),
        ("share/" + package_name + "/rviz", ["rviz/warehouse_robot.rviz"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Hongbo Miao",
    maintainer_email="me@hongbomiao.com",
    description="Warehouse robot that delivers goods and stops for people",
    license="MIT",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "collision_monitor_node = warehouse_robot.collision_monitor_node:main",
            "delivery_node = warehouse_robot.delivery_node:main",
            "warehouse_simulator_node = warehouse_robot.warehouse_simulator_node:main",
        ],
    },
)
