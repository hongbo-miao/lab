use ros_env::geometry_msgs::msg::{Pose as PoseMessage, Transform};

#[derive(Clone, Copy, Debug, Default)]
pub struct Pose {
    pub x: f64,
    pub y: f64,
    pub yaw: f64,
}

impl Pose {
    /// Takes a step from this pose, where the step is seen from this pose
    pub fn compose(self, step: Pose) -> Pose {
        let (sin, cos) = self.yaw.sin_cos();
        Pose {
            x: self.x + step.x * cos - step.y * sin,
            y: self.y + step.x * sin + step.y * cos,
            yaw: self.yaw + step.yaw,
        }
    }

    pub fn inverse(self) -> Pose {
        let (sin, cos) = self.yaw.sin_cos();
        Pose {
            x: -self.x * cos - self.y * sin,
            y: self.x * sin - self.y * cos,
            yaw: -self.yaw,
        }
    }
}

impl From<&PoseMessage> for Pose {
    fn from(message: &PoseMessage) -> Self {
        Pose {
            x: message.position.x,
            y: message.position.y,
            yaw: 2.0 * message.orientation.z.atan2(message.orientation.w),
        }
    }
}

impl From<Pose> for PoseMessage {
    fn from(pose: Pose) -> Self {
        let mut message = PoseMessage::default();
        message.position.x = pose.x;
        message.position.y = pose.y;
        message.orientation.z = (pose.yaw / 2.0).sin();
        message.orientation.w = (pose.yaw / 2.0).cos();
        message
    }
}

impl From<Pose> for Transform {
    fn from(pose: Pose) -> Self {
        let message = PoseMessage::from(pose);
        let mut transform = Transform::default();
        transform.translation.x = message.position.x;
        transform.translation.y = message.position.y;
        transform.rotation = message.orientation;
        transform
    }
}
