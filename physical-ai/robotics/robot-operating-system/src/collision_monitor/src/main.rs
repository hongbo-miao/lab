mod stop_zone;

use std::time::{Duration, Instant};

use anyhow::Result;
use rclrs::{
    Context, CreateBasicExecutor, Node, Publisher, RclrsError, RclrsErrorFilter, SpinOptions,
    log_info,
};
use ros_env::geometry_msgs::msg::Twist;
use ros_env::sensor_msgs::msg::LaserScan;
use ros_env::visualization_msgs::msg::{Marker, MarkerArray};

use crate::stop_zone::StopZone;

const SCAN_TIMEOUT: Duration = Duration::from_millis(500);
const CLEAR_MARGIN_M: f64 = 0.1;

struct CollisionMonitor {
    node: Node,
    command_publisher: Publisher<Twist>,
    marker_publisher: Publisher<MarkerArray>,
    stop_zone: StopZone,
    scan_time: Option<Instant>,
    is_blocked: bool,
}

impl CollisionMonitor {
    fn receive_scan(&mut self, scan: &LaserScan) -> Result<(), RclrsError> {
        // An empty scan sees nothing, so treat it like a missing scan
        if scan.ranges.is_empty() {
            return Ok(());
        }
        self.scan_time = Some(Instant::now());
        // Clear only with some extra space, or lidar noise makes the robot stop and go
        let margin_m = if self.is_blocked { CLEAR_MARGIN_M } else { 0.0 };
        let is_blocked = self.stop_zone.grow(margin_m).is_blocked(scan);
        if is_blocked != self.is_blocked {
            let status = if is_blocked { "blocked" } else { "clear" };
            log_info!(self.node.logger(), "Path {status}");
            if is_blocked {
                self.command_publisher.publish(Twist::default())?;
            }
        }
        self.is_blocked = is_blocked;
        self.publish_stop_zone()
    }

    fn has_recent_scan(&self) -> bool {
        self.scan_time
            .is_some_and(|scan_time| scan_time.elapsed() <= SCAN_TIMEOUT)
    }

    fn receive_command(&self, mut command: Twist) -> Result<(), RclrsError> {
        // Without a recent scan the robot is blind, so it must not move
        if !self.has_recent_scan() {
            command = Twist::default();
        } else if self.is_blocked {
            command.linear.x = command.linear.x.min(0.0);
        }
        self.command_publisher.publish(command)
    }

    fn publish_stop_zone(&self) -> Result<(), RclrsError> {
        let mut marker = Marker {
            ns: "stop_zone".into(),
            type_: Marker::CUBE,
            ..Default::default()
        };
        marker.header.frame_id = "base_link".into();
        marker.pose.position.x = self.stop_zone.distance_m / 2.0;
        marker.pose.position.z = 0.02;
        marker.scale.x = self.stop_zone.distance_m;
        marker.scale.y = self.stop_zone.width_m;
        marker.scale.z = 0.02;
        marker.color.r = if self.is_blocked { 0.9 } else { 0.1 };
        marker.color.g = if self.is_blocked { 0.1 } else { 0.8 };
        marker.color.b = 0.1;
        marker.color.a = 0.6;
        self.marker_publisher.publish(MarkerArray {
            markers: vec![marker],
        })
    }
}

fn main() -> Result<()> {
    let mut executor = Context::default_from_env()?.create_basic_executor();
    let node = executor.create_node("collision_monitor_node")?;

    let stop_distance_m = node
        .declare_parameter("stop_distance_m")
        .default(0.9)
        .read_only()?;
    let stop_width_m = node
        .declare_parameter("stop_width_m")
        .default(0.7)
        .read_only()?;

    let worker = node.create_worker(CollisionMonitor {
        node: node.clone(),
        command_publisher: node.create_publisher("cmd_vel")?,
        marker_publisher: node.create_publisher("markers")?,
        stop_zone: StopZone {
            distance_m: stop_distance_m.get(),
            width_m: stop_width_m.get(),
        },
        scan_time: None,
        is_blocked: false,
    });
    let _scan_subscription =
        worker.create_subscription("scan", |monitor: &mut CollisionMonitor, scan: LaserScan| {
            monitor.receive_scan(&scan).expect("Failed to publish");
        })?;
    let _command_subscription = worker.create_subscription(
        "cmd_vel_raw",
        |monitor: &mut CollisionMonitor, command: Twist| {
            monitor.receive_command(command).expect("Failed to publish");
        },
    )?;

    executor.spin(SpinOptions::default()).first_error()?;
    Ok(())
}
