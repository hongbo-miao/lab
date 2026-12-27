import dagster as dg
import maintenance

defs = dg.Definitions(
    jobs=[maintenance.store_maintenance],
    schedules=[maintenance.daily_store_maintenance],
)
