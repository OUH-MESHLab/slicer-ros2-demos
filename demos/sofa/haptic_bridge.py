"""Haptic force bridge — separate process that reads force values from
a temp file written by sofa_ros_demo.py and publishes them as
WrenchStamped on /arm/servo_cf for the sensable_phantom node.

Launched automatically by sofa-ros-demo.sh when HAPTICS=1.
"""

import os
import sys
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import WrenchStamped

FORCE_FILE = os.environ.get("HAPTIC_FORCE_FILE", "/tmp/sofa_haptic_force")
RATE_HZ = 50


def main():
    rclpy.init()
    node = Node("sofa_haptic_bridge")
    pub = node.create_publisher(WrenchStamped, "/arm/servo_cf", 1)
    print("[haptic-bridge] publishing on /arm/servo_cf, reading from {}".format(FORCE_FILE))

    msg = WrenchStamped()
    msg.header.frame_id = "tip"
    period = 1.0 / RATE_HZ

    try:
        while rclpy.ok():
            try:
                with open(FORCE_FILE, "r") as f:
                    parts = f.read().strip().split()
                if len(parts) >= 3:
                    msg.wrench.force.x = float(parts[0])
                    msg.wrench.force.y = float(parts[1])
                    msg.wrench.force.z = float(parts[2])
                else:
                    msg.wrench.force.x = 0.0
                    msg.wrench.force.y = 0.0
                    msg.wrench.force.z = 0.0
            except (FileNotFoundError, ValueError):
                msg.wrench.force.x = 0.0
                msg.wrench.force.y = 0.0
                msg.wrench.force.z = 0.0
            pub.publish(msg)
            time.sleep(period)
    except KeyboardInterrupt:
        pass
    finally:
        msg.wrench.force.x = 0.0
        msg.wrench.force.y = 0.0
        msg.wrench.force.z = 0.0
        pub.publish(msg)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
