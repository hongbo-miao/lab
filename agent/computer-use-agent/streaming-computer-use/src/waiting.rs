use std::sync::mpsc::{Receiver, RecvTimeoutError};
use std::time::{Duration, Instant};
use std::{hint, thread};

/// macOS wakes up a few percent too late, so the last bit is spent awake
const AWAKE_TIME: Duration = Duration::from_millis(2);

/// How long it is safe to sleep before a deadline.
fn safe_sleep(left: Duration) -> Duration {
    left.saturating_sub(AWAKE_TIME).mul_f64(0.9)
}

pub fn sleep_until(deadline: Instant) {
    loop {
        let left = deadline.saturating_duration_since(Instant::now());
        if left.is_zero() {
            return;
        }
        match safe_sleep(left) {
            Duration::ZERO => hint::spin_loop(),
            sleep => thread::sleep(sleep),
        }
    }
}

/// Like `recv_timeout`, but it does not return late.
pub fn receive_until<T>(receiver: &Receiver<T>, deadline: Instant) -> Result<T, RecvTimeoutError> {
    loop {
        let left = deadline.saturating_duration_since(Instant::now());
        match receiver.recv_timeout(safe_sleep(left)) {
            Err(RecvTimeoutError::Timeout) if !left.is_zero() => hint::spin_loop(),
            result => return result,
        }
    }
}

#[cfg(test)]
mod tests {
    use std::sync::mpsc::channel;

    use super::*;

    #[test]
    fn never_wakes_up_early() {
        let deadline = Instant::now() + Duration::from_millis(20);
        sleep_until(deadline);
        assert!(Instant::now() >= deadline);

        let (sender, receiver) = channel();
        let deadline = Instant::now() + Duration::from_millis(20);
        assert!(receive_until(&receiver, deadline).is_err());
        assert!(Instant::now() >= deadline);
        sender.send(1).unwrap();
        assert_eq!(receive_until(&receiver, deadline), Ok(1));
    }
}
