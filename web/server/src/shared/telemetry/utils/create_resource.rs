use opentelemetry::KeyValue;
use opentelemetry_sdk::Resource;

use crate::shared::telemetry::constants::git_commit::GIT_COMMIT;
use crate::shared::telemetry::constants::service_name::SERVICE_NAME;

pub fn create_resource() -> Resource {
    let mut resource = Resource::builder()
        .with_service_name(SERVICE_NAME)
        .with_attribute(KeyValue::new(
            "service.instance.id",
            format!("{:032x}", rand::random::<u128>()),
        ));
    if let Some(commit) = GIT_COMMIT {
        resource = resource.with_attribute(KeyValue::new("service.version", commit));
    }
    resource.build()
}
