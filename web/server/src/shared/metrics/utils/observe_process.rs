use std::time::{Duration, Instant};

use opentelemetry::metrics::MeterProvider;
use opentelemetry_sdk::metrics::SdkMeterProvider;
use sysinfo::{ProcessRefreshKind, ProcessesToUpdate, System};

// https://opentelemetry.io/docs/specs/semconv/system/process-metrics/
pub fn observe_process(meter_provider: &SdkMeterProvider) {
    let Ok(pid) = sysinfo::get_current_pid() else {
        return;
    };
    let read_process = move |refresh_kind: ProcessRefreshKind| {
        let mut system = System::new().ok()?;
        system.refresh_processes_specifics(ProcessesToUpdate::Some(&[pid]), false, refresh_kind);
        Some(system)
    };
    let start = Instant::now();
    let meter = meter_provider.meter("web-server");
    meter
        .i64_observable_up_down_counter("process.memory.usage")
        .with_unit("By")
        .with_callback(move |observer| {
            let system = read_process(ProcessRefreshKind::nothing().with_memory());
            if let Some(memory) = system
                .as_ref()
                .and_then(|system| system.process(pid))
                .and_then(|process| i64::try_from(process.memory()).ok())
            {
                observer.observe(memory, &[]);
            }
        })
        .build();
    meter
        .f64_observable_counter("process.cpu.time")
        .with_unit("s")
        .with_callback(move |observer| {
            let system = read_process(ProcessRefreshKind::nothing().with_cpu());
            if let Some(process) = system.as_ref().and_then(|system| system.process(pid)) {
                let cpu_time = Duration::from_millis(process.accumulated_cpu_time());
                observer.observe(cpu_time.as_secs_f64(), &[]);
            }
        })
        .build();
    meter
        .f64_observable_gauge("process.uptime")
        .with_unit("s")
        .with_callback(move |observer| observer.observe(start.elapsed().as_secs_f64(), &[]))
        .build();
}
