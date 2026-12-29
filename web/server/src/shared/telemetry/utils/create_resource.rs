use opentelemetry::KeyValue;
use opentelemetry_sdk::Resource;

pub fn create_resource() -> Resource {
    let mut resource = Resource::builder()
        .with_service_name("hongbomiao-com-web-server")
        .with_attribute(KeyValue::new(
            "service.instance.id",
            format!("{:032x}", rand::random::<u128>()),
        ));
    if let Ok(commit) = std::env::var("RENDER_GIT_COMMIT") {
        resource = resource.with_attribute(KeyValue::new("service.version", commit));
    }
    resource.build()
}
