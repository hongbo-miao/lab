mod particle_filter;
mod pose;
mod score_map;

use anyhow::Result;
use rclrs::{
    Context, CreateBasicExecutor, IntoPrimitiveOptions, Publisher, RclrsError, RclrsErrorFilter,
    SpinOptions,
};
use ros_env::geometry_msgs::msg::{PoseArray, PoseWithCovarianceStamped, TransformStamped};
use ros_env::nav_msgs::msg::{OccupancyGrid, Odometry};
use ros_env::sensor_msgs::msg::LaserScan;
use ros_env::tf2_msgs::msg::TFMessage;

use crate::particle_filter::ParticleFilter;
use crate::pose::Pose;
use crate::score_map::ScoreMap;

// Neighboring beams say almost the same, so a few are enough
const BEAM_STEP: usize = 10;

struct Localization {
    particles_publisher: Publisher<PoseArray>,
    transform_publisher: Publisher<TFMessage>,
    start: Pose,
    filter: Option<ParticleFilter>,
    odometry: Option<Pose>,
    scan_odometry: Option<Pose>,
    map_to_odom: Option<Pose>,
}

impl Localization {
    fn receive_map(&mut self, map: &OccupancyGrid) {
        self.filter = Some(ParticleFilter::new(
            self.start,
            ScoreMap::new(map),
            &mut rand::rng(),
        ));
    }

    fn receive_start(&mut self, message: &PoseWithCovarianceStamped) {
        self.start = Pose::from(&message.pose.pose);
        if let Some(filter) = &mut self.filter {
            filter.spread(self.start, &mut rand::rng());
        }
    }

    fn receive_odometry(&mut self, message: Odometry) -> Result<(), RclrsError> {
        self.odometry = Some(Pose::from(&message.pose.pose));
        let Some(map_to_odom) = self.map_to_odom else {
            return Ok(());
        };
        let mut transform = TransformStamped::default();
        transform.header.stamp = message.header.stamp;
        transform.header.frame_id = "map".into();
        transform.child_frame_id = "odom".into();
        transform.transform = map_to_odom.into();
        self.transform_publisher.publish(TFMessage {
            transforms: vec![transform],
        })
    }

    fn receive_scan(&mut self, scan: LaserScan) -> Result<(), RclrsError> {
        let (Some(filter), Some(odometry)) = (&mut self.filter, self.odometry) else {
            return Ok(());
        };
        let last_odometry = self.scan_odometry.replace(odometry).unwrap_or(odometry);
        let rng = &mut rand::rng();
        filter.predict(last_odometry.inverse().compose(odometry), rng);
        filter.correct(&get_points(&scan), rng);
        // The difference between where the robot is and where the wheels say it is
        self.map_to_odom = Some(filter.get_mean().compose(odometry.inverse()));

        let mut particles = PoseArray::default();
        particles.header.stamp = scan.header.stamp;
        particles.header.frame_id = "map".into();
        particles.poses = filter.particles.iter().copied().map(Into::into).collect();
        self.particles_publisher.publish(particles)
    }
}

fn get_points(scan: &LaserScan) -> Vec<(f64, f64)> {
    scan.ranges
        .iter()
        .enumerate()
        .step_by(BEAM_STEP)
        .filter(|(_, distance)| (scan.range_min..=scan.range_max).contains(*distance))
        .map(|(index, &distance)| {
            let angle = f64::from(scan.angle_min) + index as f64 * f64::from(scan.angle_increment);
            let distance = f64::from(distance);
            (distance * angle.cos(), distance * angle.sin())
        })
        .collect()
}

fn main() -> Result<()> {
    let mut executor = Context::default_from_env()?.create_basic_executor();
    let node = executor.create_node("localization_node")?;

    let start_x = node.declare_parameter("start_x").default(0.0).read_only()?;
    let start_y = node.declare_parameter("start_y").default(0.0).read_only()?;
    let start_yaw = node
        .declare_parameter("start_yaw")
        .default(0.0)
        .read_only()?;

    let worker = node.create_worker(Localization {
        particles_publisher: node.create_publisher("particles")?,
        transform_publisher: node.create_publisher("/tf")?,
        start: Pose {
            x: start_x.get(),
            y: start_y.get(),
            yaw: start_yaw.get(),
        },
        filter: None,
        odometry: None,
        scan_odometry: None,
        map_to_odom: None,
    });
    let _map_subscription = worker.create_subscription(
        "map".transient_local(),
        |localization: &mut Localization, map: OccupancyGrid| localization.receive_map(&map),
    )?;
    let _start_subscription = worker.create_subscription(
        "initialpose",
        |localization: &mut Localization, start: PoseWithCovarianceStamped| {
            localization.receive_start(&start);
        },
    )?;
    let _odometry_subscription = worker.create_subscription(
        "odom",
        |localization: &mut Localization, odometry: Odometry| {
            localization
                .receive_odometry(odometry)
                .expect("Failed to publish");
        },
    )?;
    let _scan_subscription = worker.create_subscription(
        "scan",
        |localization: &mut Localization, scan: LaserScan| {
            localization.receive_scan(scan).expect("Failed to publish");
        },
    )?;

    executor.spin(SpinOptions::default()).first_error()?;
    Ok(())
}
