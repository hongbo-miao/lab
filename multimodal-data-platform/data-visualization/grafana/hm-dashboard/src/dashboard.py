from grafana_foundation_sdk.builders import (
    common,
    dashboardv2,
    gauge,
    prometheus,
    resource,
    testdata,
    timeseries,
)
from grafana_foundation_sdk.models import units
from grafana_foundation_sdk.models.resource import Manifest

DASHBOARD_NAME = "python-generated-example-dashboard"


def build_dashboard() -> Manifest:
    random_walk = dashboardv2.QueryGroup().target(
        dashboardv2.Target().query(
            testdata.QueryV2()
            .datasource(
                dashboardv2.Dashboardv2DataQueryKindDatasource().name("grafana"),
            )
            .query_type("randomWalk"),
        ),
    )
    prometheus_http_requests = dashboardv2.QueryGroup().target(
        dashboardv2.Target().query(
            prometheus.QueryV2()
            .expr("rate(prometheus_http_requests_total[5m])")
            .legend_format("{{ handler }}"),
        ),
    )
    legend = common.VizLegendOptions().show_legend(show_legend=True)
    dashboard = (
        dashboardv2.Dashboard("Python generated example dashboard")
        .description(
            "Example dashboard using the Random Walk and default Prometheus datasource",
        )
        .tags(["example"])
        .time_settings(
            dashboardv2.TimeSettings()
            .timezone("browser")
            .from_val("now-1h")
            .to("now")
            .auto_refresh("10s"),
        )
        .element(
            "random-walk-time-series",
            dashboardv2.Panel()
            .id(1)
            .title("Random Walk")
            .data(random_walk)
            .visualization(timeseries.VisualizationV2().legend(legend)),
        )
        .element(
            "random-walk-gauge",
            dashboardv2.Panel()
            .id(2)
            .title("Random Walk")
            .data(random_walk)
            .visualization(gauge.VisualizationV2().min(0).max(100)),
        )
        .element(
            "prometheus-http-requests",
            dashboardv2.Panel()
            .id(3)
            .title("Prometheus http requests")
            .data(prometheus_http_requests)
            .visualization(
                timeseries.VisualizationV2().unit(units.OpsPerSecond).legend(legend),
            ),
        )
        .layout(
            dashboardv2.grid()
            .item(
                dashboardv2.grid_item("random-walk-time-series")
                .x(0)
                .y(0)
                .width(10)
                .height(5),
            )
            .item(
                dashboardv2.grid_item("random-walk-gauge")
                .x(10)
                .y(0)
                .width(5)
                .height(5),
            )
            .item(
                dashboardv2.grid_item("prometheus-http-requests")
                .x(0)
                .y(5)
                .width(15)
                .height(5),
            ),
        )
    )
    # Without this annotation, an Editor service account cannot update the dashboard it created
    metadata = resource.named(DASHBOARD_NAME).annotations(
        {"grafana.app/grant-permissions": "default"},
    )
    return (
        resource.Manifest()
        .api_version("dashboard.grafana.app/v2")
        .kind("Dashboard")
        .metadata(metadata)
        .spec(dashboard.build())
        .build()
    )
