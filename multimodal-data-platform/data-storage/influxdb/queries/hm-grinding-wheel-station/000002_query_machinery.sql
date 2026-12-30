select
    date_bin(interval '1 minute', time) as minute,
    "stationID",
    avg(grinding_time) as grinding_time,
    avg(oil_temp) as oil_temp,
    avg(pressure) as pressure,
    avg(pressure_target) as pressure_target,
    avg(rework_time) as rework_time
from machinery
where time >= '2021-08-01T00:00:00Z' and time < '2021-08-02T00:00:00Z'
group by minute, "stationID"
order by "stationID", minute;
