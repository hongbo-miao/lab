use sentry::{ClientInitGuard, ClientOptions};

use crate::shared::error_tracking::constants::sentry_dsn::SENTRY_DSN;
use crate::shared::telemetry::constants::git_commit::GIT_COMMIT;

// Only on Render, so local runs and tests do not report errors
pub fn initialize_sentry() -> Option<ClientInitGuard> {
    std::env::var_os("RENDER")?;
    let guard = sentry::init(
        ClientOptions::new()
            .dsn(SENTRY_DSN)
            .maybe_release(GIT_COMMIT),
    );
    add_panic_location();
    Some(guard)
}

// The release binary has no symbols, so the stack trace alone does not show where it panicked
fn add_panic_location() {
    let next = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        if let Some(location) = info.location() {
            sentry::configure_scope(|scope| scope.set_tag("panic.location", location));
        }
        next(info);
    }));
}
